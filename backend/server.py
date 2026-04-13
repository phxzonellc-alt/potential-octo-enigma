from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, APIRouter, HTTPException, Request, Depends, UploadFile, File, Form
from fastapi.responses import JSONResponse, StreamingResponse
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
import bcrypt
import jwt
import secrets
import aiofiles
import fitz  # PyMuPDF
from bson import ObjectId
import pytesseract
from PIL import Image
import io

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

ROOT_DIR = Path(__file__).parent

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Configuration
JWT_SECRET = os.environ.get('JWT_SECRET', secrets.token_hex(32))
JWT_ALGORITHM = "HS256"

# Emergent LLM Key
EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY', '')

# Upload directory
UPLOAD_DIR = ROOT_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

# Create the main app
app = FastAPI(title="PDF Indexer AI")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# ============== MODELS ==============

class UserRegister(BaseModel):
    email: EmailStr
    password: str
    name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    role: str
    created_at: datetime

class DocumentResponse(BaseModel):
    id: str
    filename: str
    original_filename: str
    page_count: int
    word_count: int
    uploaded_at: datetime
    user_id: str

class SearchQuery(BaseModel):
    query: str
    document_ids: Optional[List[str]] = None

class InquiryRequest(BaseModel):
    document_id: str
    question: str

class ReportRequest(BaseModel):
    document_ids: List[str]
    report_type: str = "summary"  # summary, detailed, comparison

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str

# ============== AUTH HELPERS ==============

def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))

def create_access_token(user_id: str, email: str) -> str:
    payload = {
        "sub": user_id,
        "email": email,
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
        "type": "access"
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

def create_refresh_token(user_id: str) -> str:
    payload = {
        "sub": user_id,
        "exp": datetime.now(timezone.utc) + timedelta(days=7),
        "type": "refresh"
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

async def get_current_user(request: Request) -> dict:
    token = request.cookies.get("access_token")
    if not token:
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[7:]
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid token type")
        user = await db.users.find_one({"_id": ObjectId(payload["sub"])})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        user["_id"] = str(user["_id"])
        user.pop("password_hash", None)
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

# ============== BRUTE FORCE PROTECTION ==============

async def check_brute_force(identifier: str):
    attempt = await db.login_attempts.find_one({"identifier": identifier})
    if attempt:
        if attempt.get("locked_until") and attempt["locked_until"] > datetime.now(timezone.utc):
            raise HTTPException(status_code=429, detail="Too many failed attempts. Try again later.")
        if attempt.get("count", 0) >= 5:
            locked_until = datetime.now(timezone.utc) + timedelta(minutes=15)
            await db.login_attempts.update_one(
                {"identifier": identifier},
                {"$set": {"locked_until": locked_until}}
            )
            raise HTTPException(status_code=429, detail="Too many failed attempts. Try again later.")

async def record_failed_attempt(identifier: str):
    await db.login_attempts.update_one(
        {"identifier": identifier},
        {"$inc": {"count": 1}, "$set": {"last_attempt": datetime.now(timezone.utc)}},
        upsert=True
    )

async def clear_failed_attempts(identifier: str):
    await db.login_attempts.delete_one({"identifier": identifier})

# ============== AUTH ENDPOINTS ==============

@api_router.post("/auth/register")
async def register(user_data: UserRegister, request: Request):
    email = user_data.email.lower()
    
    # Check if email exists
    existing = await db.users.find_one({"email": email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    user_doc = {
        "email": email,
        "password_hash": hash_password(user_data.password),
        "name": user_data.name,
        "role": "user",
        "created_at": datetime.now(timezone.utc)
    }
    result = await db.users.insert_one(user_doc)
    user_id = str(result.inserted_id)
    
    # Create tokens
    access_token = create_access_token(user_id, email)
    refresh_token = create_refresh_token(user_id)
    
    response = JSONResponse(content={
        "id": user_id,
        "email": email,
        "name": user_data.name,
        "role": "user"
    })
    response.set_cookie(key="access_token", value=access_token, httponly=True, secure=False, samesite="lax", max_age=3600, path="/")
    response.set_cookie(key="refresh_token", value=refresh_token, httponly=True, secure=False, samesite="lax", max_age=604800, path="/")
    return response

@api_router.post("/auth/login")
async def login(user_data: UserLogin, request: Request):
    email = user_data.email.lower()
    ip = request.client.host if request.client else "unknown"
    identifier = f"{ip}:{email}"
    
    # Check brute force
    await check_brute_force(identifier)
    
    # Find user
    user = await db.users.find_one({"email": email})
    if not user:
        await record_failed_attempt(identifier)
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    # Verify password
    if not verify_password(user_data.password, user["password_hash"]):
        await record_failed_attempt(identifier)
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    # Clear failed attempts
    await clear_failed_attempts(identifier)
    
    user_id = str(user["_id"])
    access_token = create_access_token(user_id, email)
    refresh_token = create_refresh_token(user_id)
    
    response = JSONResponse(content={
        "id": user_id,
        "email": email,
        "name": user["name"],
        "role": user["role"]
    })
    response.set_cookie(key="access_token", value=access_token, httponly=True, secure=False, samesite="lax", max_age=3600, path="/")
    response.set_cookie(key="refresh_token", value=refresh_token, httponly=True, secure=False, samesite="lax", max_age=604800, path="/")
    return response

@api_router.post("/auth/logout")
async def logout():
    response = JSONResponse(content={"message": "Logged out"})
    response.delete_cookie("access_token", path="/")
    response.delete_cookie("refresh_token", path="/")
    return response

@api_router.get("/auth/me")
async def get_me(user: dict = Depends(get_current_user)):
    return {
        "id": user["_id"],
        "email": user["email"],
        "name": user["name"],
        "role": user["role"]
    }

@api_router.post("/auth/refresh")
async def refresh_token(request: Request):
    token = request.cookies.get("refresh_token")
    if not token:
        raise HTTPException(status_code=401, detail="No refresh token")
    
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid token type")
        
        user = await db.users.find_one({"_id": ObjectId(payload["sub"])})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        
        user_id = str(user["_id"])
        access_token = create_access_token(user_id, user["email"])
        
        response = JSONResponse(content={"message": "Token refreshed"})
        response.set_cookie(key="access_token", value=access_token, httponly=True, secure=False, samesite="lax", max_age=3600, path="/")
        return response
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Refresh token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid refresh token")

@api_router.post("/auth/forgot-password")
async def forgot_password(data: ForgotPasswordRequest):
    email = data.email.lower()
    user = await db.users.find_one({"email": email})
    
    # Always return success to prevent email enumeration
    if user:
        token = secrets.token_urlsafe(32)
        await db.password_reset_tokens.insert_one({
            "user_id": str(user["_id"]),
            "token": token,
            "expires_at": datetime.now(timezone.utc) + timedelta(hours=1),
            "used": False
        })
        logger.info(f"Password reset link: /reset-password?token={token}")
    
    return {"message": "If your email is registered, you will receive a reset link"}

@api_router.post("/auth/reset-password")
async def reset_password(data: ResetPasswordRequest):
    token_doc = await db.password_reset_tokens.find_one({
        "token": data.token,
        "used": False,
        "expires_at": {"$gt": datetime.now(timezone.utc)}
    })
    
    if not token_doc:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")
    
    await db.users.update_one(
        {"_id": ObjectId(token_doc["user_id"])},
        {"$set": {"password_hash": hash_password(data.new_password)}}
    )
    
    await db.password_reset_tokens.update_one(
        {"_id": token_doc["_id"]},
        {"$set": {"used": True}}
    )
    
    return {"message": "Password reset successful"}

# ============== PDF EXTRACTION WITH OCR ==============

OCR_MIN_WORDS_THRESHOLD = 5  # If a page has fewer words than this, try OCR

def extract_page_text_with_ocr(page, dpi=300):
    """Extract text from a PDF page. Falls back to OCR if embedded text is sparse."""
    text = page.get_text().strip()
    
    # If the page has enough embedded text, use it directly
    if len(text.split()) >= OCR_MIN_WORDS_THRESHOLD:
        return text, False
    
    # Fall back to OCR: render page as image, then run Tesseract
    try:
        mat = fitz.Matrix(dpi / 72, dpi / 72)
        pix = page.get_pixmap(matrix=mat)
        img_data = pix.tobytes("png")
        img = Image.open(io.BytesIO(img_data))
        ocr_text = pytesseract.image_to_string(img).strip()
        
        # Use OCR result if it yielded more words
        if len(ocr_text.split()) > len(text.split()):
            return ocr_text, True
        return text, False
    except Exception as e:
        logger.warning(f"OCR failed for page: {e}")
        return text, False

def extract_pdf_content(file_path: str):
    """Extract all text from a PDF, using OCR for scanned pages."""
    doc = fitz.open(file_path)
    page_count = len(doc)
    full_text = ""
    pages_text = []
    ocr_used = False
    
    for page_num, page in enumerate(doc):
        page_text, used_ocr = extract_page_text_with_ocr(page)
        if used_ocr:
            ocr_used = True
        full_text += page_text + "\n"
        pages_text.append({
            "page_number": page_num + 1,
            "text": page_text
        })
    
    doc.close()
    word_count = len(full_text.split())
    
    return {
        "page_count": page_count,
        "word_count": word_count,
        "full_text": full_text,
        "pages": pages_text,
        "ocr_used": ocr_used
    }

# ============== DOCUMENT ENDPOINTS ==============

@api_router.post("/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user)
):
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    
    # Generate unique filename
    file_id = str(uuid.uuid4())
    filename = f"{file_id}.pdf"
    file_path = UPLOAD_DIR / filename
    
    # Save file
    async with aiofiles.open(file_path, 'wb') as out_file:
        content = await file.read()
        await out_file.write(content)
    
    # Extract text and metadata using PyMuPDF + OCR
    try:
        extracted = extract_pdf_content(str(file_path))
        page_count = extracted["page_count"]
        word_count = extracted["word_count"]
        full_text = extracted["full_text"]
        pages_text = extracted["pages"]
        ocr_used = extracted["ocr_used"]
        if ocr_used:
            logger.info(f"OCR was used for scanned pages in {file.filename}")
    except Exception as e:
        logger.error(f"Error extracting PDF: {e}")
        os.remove(file_path)
        raise HTTPException(status_code=400, detail="Failed to process PDF")
    
    # Store in MongoDB
    doc_data = {
        "filename": filename,
        "original_filename": file.filename,
        "file_path": str(file_path),
        "user_id": user["_id"],
        "page_count": page_count,
        "word_count": word_count,
        "full_text": full_text,
        "pages": pages_text,
        "ocr_used": ocr_used,
        "uploaded_at": datetime.now(timezone.utc)
    }
    result = await db.documents.insert_one(doc_data)
    
    return {
        "id": str(result.inserted_id),
        "filename": filename,
        "original_filename": file.filename,
        "page_count": page_count,
        "word_count": word_count,
        "ocr_used": ocr_used,
        "uploaded_at": doc_data["uploaded_at"].isoformat()
    }

@api_router.post("/documents/upload-bulk")
async def upload_documents_bulk(
    files: List[UploadFile] = File(...),
    user: dict = Depends(get_current_user)
):
    results = []
    errors = []
    
    for file in files:
        if not file.filename.lower().endswith('.pdf'):
            errors.append({"filename": file.filename, "error": "Not a PDF file"})
            continue
        
        file_id = str(uuid.uuid4())
        filename = f"{file_id}.pdf"
        file_path = UPLOAD_DIR / filename
        
        try:
            async with aiofiles.open(file_path, 'wb') as out_file:
                content = await file.read()
                await out_file.write(content)
            
            extracted = extract_pdf_content(str(file_path))
            
            doc_data = {
                "filename": filename,
                "original_filename": file.filename,
                "file_path": str(file_path),
                "user_id": user["_id"],
                "page_count": extracted["page_count"],
                "word_count": extracted["word_count"],
                "full_text": extracted["full_text"],
                "pages": extracted["pages"],
                "ocr_used": extracted["ocr_used"],
                "uploaded_at": datetime.now(timezone.utc)
            }
            result = await db.documents.insert_one(doc_data)
            
            results.append({
                "id": str(result.inserted_id),
                "filename": filename,
                "original_filename": file.filename,
                "page_count": extracted["page_count"],
                "word_count": extracted["word_count"],
                "ocr_used": extracted["ocr_used"],
                "uploaded_at": doc_data["uploaded_at"].isoformat()
            })
        except Exception as e:
            logger.error(f"Error processing {file.filename}: {e}")
            errors.append({"filename": file.filename, "error": str(e)})
            try:
                os.remove(file_path)
            except:
                pass
    
    return {"uploaded": results, "errors": errors, "total_uploaded": len(results), "total_errors": len(errors)}

@api_router.get("/documents")
async def get_documents(user: dict = Depends(get_current_user)):
    cursor = db.documents.find(
        {"user_id": user["_id"]},
        {"full_text": 0, "pages": 0}  # Exclude large fields
    ).sort("uploaded_at", -1)
    
    documents = []
    async for doc in cursor:
        documents.append({
            "id": str(doc["_id"]),
            "filename": doc["filename"],
            "original_filename": doc["original_filename"],
            "page_count": doc["page_count"],
            "word_count": doc["word_count"],
            "ocr_used": doc.get("ocr_used", False),
            "uploaded_at": doc["uploaded_at"].isoformat() if isinstance(doc["uploaded_at"], datetime) else doc["uploaded_at"]
        })
    
    return documents

@api_router.get("/documents/{document_id}")
async def get_document(document_id: str, user: dict = Depends(get_current_user)):
    try:
        doc = await db.documents.find_one({
            "_id": ObjectId(document_id),
            "user_id": user["_id"]
        })
    except:
        raise HTTPException(status_code=404, detail="Document not found")
    
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return {
        "id": str(doc["_id"]),
        "filename": doc["filename"],
        "original_filename": doc["original_filename"],
        "page_count": doc["page_count"],
        "word_count": doc["word_count"],
        "full_text": doc["full_text"],
        "pages": doc["pages"],
        "ocr_used": doc.get("ocr_used", False),
        "uploaded_at": doc["uploaded_at"].isoformat() if isinstance(doc["uploaded_at"], datetime) else doc["uploaded_at"]
    }

@api_router.delete("/documents/{document_id}")
async def delete_document(document_id: str, user: dict = Depends(get_current_user)):
    try:
        doc = await db.documents.find_one({
            "_id": ObjectId(document_id),
            "user_id": user["_id"]
        })
    except:
        raise HTTPException(status_code=404, detail="Document not found")
    
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Delete file
    try:
        os.remove(doc["file_path"])
    except:
        pass
    
    # Delete from MongoDB
    await db.documents.delete_one({"_id": ObjectId(document_id)})
    
    # Delete related inquiries
    await db.inquiries.delete_many({"document_id": document_id})
    
    return {"message": "Document deleted"}

# ============== SEARCH ENDPOINT ==============

@api_router.post("/search")
async def search_documents(query: SearchQuery, user: dict = Depends(get_current_user)):
    search_filter = {"user_id": user["_id"]}
    
    if query.document_ids:
        try:
            search_filter["_id"] = {"$in": [ObjectId(id) for id in query.document_ids]}
        except:
            pass
    
    # Simple text search
    search_terms = query.query.lower().split()
    
    cursor = db.documents.find(search_filter).sort("uploaded_at", -1)
    
    results = []
    async for doc in cursor:
        full_text_lower = doc["full_text"].lower()
        
        # Check if any search term is in the document
        matches = any(term in full_text_lower for term in search_terms)
        if not matches and search_terms:
            continue
        
        # Find matching excerpts
        excerpts = []
        for page in doc["pages"]:
            page_text_lower = page["text"].lower()
            for term in search_terms:
                if term in page_text_lower:
                    # Find context around the match
                    idx = page_text_lower.find(term)
                    start = max(0, idx - 100)
                    end = min(len(page["text"]), idx + len(term) + 100)
                    excerpt = page["text"][start:end]
                    excerpts.append({
                        "page_number": page["page_number"],
                        "text": f"...{excerpt}...",
                        "term": term
                    })
                    if len(excerpts) >= 3:
                        break
            if len(excerpts) >= 3:
                break
        
        results.append({
            "id": str(doc["_id"]),
            "original_filename": doc["original_filename"],
            "page_count": doc["page_count"],
            "word_count": doc["word_count"],
            "excerpts": excerpts[:3],
            "uploaded_at": doc["uploaded_at"].isoformat() if isinstance(doc["uploaded_at"], datetime) else doc["uploaded_at"]
        })
    
    return results

# ============== AI INQUIRY ENDPOINT ==============

@api_router.post("/inquiry")
async def inquiry_document(request_data: InquiryRequest, user: dict = Depends(get_current_user)):
    try:
        doc = await db.documents.find_one({
            "_id": ObjectId(request_data.document_id),
            "user_id": user["_id"]
        })
    except:
        raise HTTPException(status_code=404, detail="Document not found")
    
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    if not EMERGENT_LLM_KEY:
        raise HTTPException(status_code=500, detail="AI service not configured")
    
    try:
        from emergentintegrations.llm.chat import LlmChat, UserMessage, FileContentWithMimeType
        
        # Use Gemini for PDF file support
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"inquiry-{request_data.document_id}-{uuid.uuid4()}",
            system_message="You are a helpful assistant that answers questions about PDF documents. Provide clear, accurate answers based on the document content. If the answer is not found in the document, say so."
        ).with_model("gemini", "gemini-2.5-flash")
        
        # Attach the PDF file
        pdf_file = FileContentWithMimeType(
            file_path=doc["file_path"],
            mime_type="application/pdf"
        )
        
        user_message = UserMessage(
            text=f"Based on this document, please answer the following question:\n\n{request_data.question}",
            file_contents=[pdf_file]
        )
        
        response = await chat.send_message(user_message)
        
        # Save inquiry to database
        inquiry_doc = {
            "document_id": request_data.document_id,
            "user_id": user["_id"],
            "question": request_data.question,
            "answer": response,
            "created_at": datetime.now(timezone.utc)
        }
        await db.inquiries.insert_one(inquiry_doc)
        
        return {
            "question": request_data.question,
            "answer": response,
            "document_id": request_data.document_id
        }
    except Exception as e:
        logger.error(f"AI inquiry error: {e}")
        raise HTTPException(status_code=500, detail=f"AI service error: {str(e)}")

@api_router.get("/inquiry/{document_id}")
async def get_inquiries(document_id: str, user: dict = Depends(get_current_user)):
    cursor = db.inquiries.find({
        "document_id": document_id,
        "user_id": user["_id"]
    }).sort("created_at", -1)
    
    inquiries = []
    async for inq in cursor:
        inquiries.append({
            "id": str(inq["_id"]),
            "question": inq["question"],
            "answer": inq["answer"],
            "created_at": inq["created_at"].isoformat() if isinstance(inq["created_at"], datetime) else inq["created_at"]
        })
    
    return inquiries

# ============== REPORT GENERATION ENDPOINT ==============

@api_router.post("/report")
async def generate_report(request_data: ReportRequest, user: dict = Depends(get_current_user)):
    if not request_data.document_ids:
        raise HTTPException(status_code=400, detail="No documents specified")
    
    # Fetch documents
    documents = []
    for doc_id in request_data.document_ids:
        try:
            doc = await db.documents.find_one({
                "_id": ObjectId(doc_id),
                "user_id": user["_id"]
            })
            if doc:
                documents.append(doc)
        except:
            continue
    
    if not documents:
        raise HTTPException(status_code=404, detail="No valid documents found")
    
    if not EMERGENT_LLM_KEY:
        raise HTTPException(status_code=500, detail="AI service not configured")
    
    try:
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        # Prepare document content for the prompt
        doc_contents = []
        for i, doc in enumerate(documents, 1):
            # Truncate if too long
            text = doc["full_text"][:10000] if len(doc["full_text"]) > 10000 else doc["full_text"]
            doc_contents.append(f"=== Document {i}: {doc['original_filename']} ===\n{text}\n")
        
        combined_content = "\n".join(doc_contents)
        
        # Generate report based on type
        if request_data.report_type == "summary":
            prompt = f"""Please provide a comprehensive summary of the following document(s). Include:
1. Main topics and themes
2. Key points and findings
3. Important details and data
4. Conclusions or recommendations if any

Documents:
{combined_content}"""
        elif request_data.report_type == "detailed":
            prompt = f"""Please provide a detailed analysis report of the following document(s). Include:
1. Executive Summary
2. Document Overview (structure, length, type)
3. Main Content Analysis
4. Key Findings and Data Points
5. Important Quotes or References
6. Conclusions and Recommendations

Documents:
{combined_content}"""
        else:  # comparison
            prompt = f"""Please compare and contrast the following documents. Include:
1. Common themes and topics
2. Key differences between documents
3. Unique points in each document
4. Overall synthesis and insights

Documents:
{combined_content}"""
        
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"report-{uuid.uuid4()}",
            system_message="You are an expert document analyst. Provide thorough, well-structured reports based on the provided documents. Use clear headings and bullet points for readability."
        ).with_model("openai", "gpt-5.2")
        
        user_message = UserMessage(text=prompt)
        response = await chat.send_message(user_message)
        
        # Save report
        report_doc = {
            "user_id": user["_id"],
            "document_ids": request_data.document_ids,
            "report_type": request_data.report_type,
            "content": response,
            "created_at": datetime.now(timezone.utc)
        }
        result = await db.reports.insert_one(report_doc)
        
        return {
            "id": str(result.inserted_id),
            "report_type": request_data.report_type,
            "content": response,
            "document_count": len(documents),
            "created_at": report_doc["created_at"].isoformat()
        }
    except Exception as e:
        logger.error(f"Report generation error: {e}")
        raise HTTPException(status_code=500, detail=f"AI service error: {str(e)}")

@api_router.get("/reports")
async def get_reports(user: dict = Depends(get_current_user)):
    cursor = db.reports.find({"user_id": user["_id"]}).sort("created_at", -1)
    
    reports = []
    async for report in cursor:
        reports.append({
            "id": str(report["_id"]),
            "report_type": report["report_type"],
            "document_count": len(report["document_ids"]),
            "content": report["content"][:200] + "..." if len(report["content"]) > 200 else report["content"],
            "created_at": report["created_at"].isoformat() if isinstance(report["created_at"], datetime) else report["created_at"]
        })
    
    return reports

@api_router.get("/reports/{report_id}")
async def get_report(report_id: str, user: dict = Depends(get_current_user)):
    try:
        report = await db.reports.find_one({
            "_id": ObjectId(report_id),
            "user_id": user["_id"]
        })
    except:
        raise HTTPException(status_code=404, detail="Report not found")
    
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    
    return {
        "id": str(report["_id"]),
        "report_type": report["report_type"],
        "document_ids": report["document_ids"],
        "content": report["content"],
        "created_at": report["created_at"].isoformat() if isinstance(report["created_at"], datetime) else report["created_at"]
    }

    return {
        "id": str(report["_id"]),
        "report_type": report["report_type"],
        "document_ids": report["document_ids"],
        "content": report["content"],
        "created_at": report["created_at"].isoformat() if isinstance(report["created_at"], datetime) else report["created_at"]
    }

@api_router.get("/reports/{report_id}/pdf")
async def export_report_pdf(report_id: str, user: dict = Depends(get_current_user)):
    try:
        report = await db.reports.find_one({
            "_id": ObjectId(report_id),
            "user_id": user["_id"]
        })
    except:
        raise HTTPException(status_code=404, detail="Report not found")
    
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    
    import io
    
    # Create PDF using PyMuPDF
    pdf_doc = fitz.open()
    
    content = report["content"]
    report_type = report["report_type"]
    created_at = report["created_at"].strftime("%B %d, %Y") if isinstance(report["created_at"], datetime) else str(report["created_at"])
    
    # Split content into lines
    lines = content.split('\n')
    
    # Page settings
    page_width = 595  # A4
    page_height = 842
    margin_left = 60
    margin_right = 60
    margin_top = 70
    margin_bottom = 60
    usable_width = page_width - margin_left - margin_right
    
    # Fonts
    font_title = "helv"
    font_body = "helv"
    
    # Create first page with title
    page = pdf_doc.new_page(width=page_width, height=page_height)
    y = margin_top
    
    # Title bar
    title_rect = fitz.Rect(margin_left, y, page_width - margin_right, y + 35)
    page.draw_rect(title_rect, color=(0, 0.184, 0.655), fill=(0, 0.184, 0.655))
    page.insert_text(
        (margin_left + 12, y + 24),
        f"{report_type.upper()} REPORT",
        fontname=font_title, fontsize=16, color=(1, 1, 1)
    )
    y += 50
    
    # Date
    page.insert_text(
        (margin_left, y),
        f"Generated: {created_at}",
        fontname=font_body, fontsize=9, color=(0.42, 0.45, 0.50)
    )
    y += 30
    
    # Separator line
    page.draw_line(fitz.Point(margin_left, y), fitz.Point(page_width - margin_right, y), color=(0.9, 0.9, 0.9), width=0.5)
    y += 20
    
    # Render content lines
    for line in lines:
        stripped = line.strip()
        if not stripped:
            y += 8
            if y > page_height - margin_bottom:
                page = pdf_doc.new_page(width=page_width, height=page_height)
                y = margin_top
            continue
        
        # Determine style
        is_h1 = stripped.startswith('# ') and not stripped.startswith('## ')
        is_h2 = stripped.startswith('## ') and not stripped.startswith('### ')
        is_h3 = stripped.startswith('### ')
        is_bullet = stripped.startswith('- ') or stripped.startswith('* ')
        is_numbered = len(stripped) > 2 and stripped[0].isdigit() and '. ' in stripped[:5]
        is_bold_line = stripped.startswith('**') and stripped.endswith('**')
        
        if is_h1:
            text = stripped.replace('# ', '', 1)
            fontsize = 16
            color = (0, 0.184, 0.655)
            fontname = font_title
            y += 8
        elif is_h2:
            text = stripped.replace('## ', '', 1)
            fontsize = 13
            color = (0, 0.184, 0.655)
            fontname = font_title
            y += 6
        elif is_h3:
            text = stripped.replace('### ', '', 1)
            fontsize = 11
            color = (0.04, 0.04, 0.04)
            fontname = font_title
            y += 4
        elif is_bold_line:
            text = stripped.strip('*')
            fontsize = 10
            color = (0.04, 0.04, 0.04)
            fontname = font_title
        elif is_bullet:
            text = "  •  " + stripped[2:]
            fontsize = 10
            color = (0.15, 0.15, 0.15)
            fontname = font_body
        elif is_numbered:
            text = "  " + stripped
            fontsize = 10
            color = (0.15, 0.15, 0.15)
            fontname = font_body
        else:
            text = stripped.replace('**', '')
            fontsize = 10
            color = (0.15, 0.15, 0.15)
            fontname = font_body
        
        # Word-wrap long lines
        words = text.split()
        current_line = ""
        for word in words:
            test_line = current_line + (" " if current_line else "") + word
            text_width = fitz.get_text_length(test_line, fontname=fontname, fontsize=fontsize)
            if text_width > usable_width and current_line:
                if y > page_height - margin_bottom:
                    page = pdf_doc.new_page(width=page_width, height=page_height)
                    y = margin_top
                page.insert_text((margin_left, y), current_line, fontname=fontname, fontsize=fontsize, color=color)
                y += fontsize + 5
                current_line = word
            else:
                current_line = test_line
        
        if current_line:
            if y > page_height - margin_bottom:
                page = pdf_doc.new_page(width=page_width, height=page_height)
                y = margin_top
            page.insert_text((margin_left, y), current_line, fontname=fontname, fontsize=fontsize, color=color)
            y += fontsize + 5
    
    # Save to buffer
    pdf_buffer = io.BytesIO()
    pdf_doc.save(pdf_buffer)
    pdf_doc.close()
    pdf_buffer.seek(0)
    
    filename = f"report-{report_type}-{report_id}.pdf"
    
    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )

# ============== HEALTH CHECK ==============

@api_router.get("/")
async def root():
    return {"message": "PDF Indexer AI API", "status": "healthy"}

# Include the router in the main app
app.include_router(api_router)

# CORS Configuration
frontend_url = os.environ.get('FRONTEND_URL', 'http://localhost:3000')
cors_origins = os.environ.get('CORS_ORIGINS', '*')
if cors_origins == '*':
    allow_origins = ["*"]
    allow_creds = False
else:
    allow_origins = cors_origins.split(',')
    allow_creds = True

# Always allow credentials for known origins
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=[frontend_url, "http://localhost:3000", "https://doc-indexer-ai.preview.emergentagent.com"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============== STARTUP EVENTS ==============

@app.on_event("startup")
async def startup_event():
    # Create indexes
    await db.users.create_index("email", unique=True)
    await db.password_reset_tokens.create_index("expires_at", expireAfterSeconds=0)
    await db.login_attempts.create_index("identifier")
    await db.documents.create_index([("user_id", 1), ("uploaded_at", -1)])
    
    # Seed admin
    admin_email = os.environ.get("ADMIN_EMAIL", "admin@example.com")
    admin_password = os.environ.get("ADMIN_PASSWORD", "admin123")
    
    existing = await db.users.find_one({"email": admin_email})
    if existing is None:
        hashed = hash_password(admin_password)
        await db.users.insert_one({
            "email": admin_email,
            "password_hash": hashed,
            "name": "Admin",
            "role": "admin",
            "created_at": datetime.now(timezone.utc)
        })
        logger.info(f"Admin user created: {admin_email}")
    elif not verify_password(admin_password, existing["password_hash"]):
        await db.users.update_one(
            {"email": admin_email},
            {"$set": {"password_hash": hash_password(admin_password)}}
        )
        logger.info("Admin password updated")
    
    # Write test credentials
    try:
        os.makedirs("/app/memory", exist_ok=True)
        with open("/app/memory/test_credentials.md", "w") as f:
            f.write(f"""# Test Credentials

## Admin Account
- Email: {admin_email}
- Password: {admin_password}
- Role: admin

## Auth Endpoints
- POST /api/auth/register
- POST /api/auth/login
- POST /api/auth/logout
- GET /api/auth/me
- POST /api/auth/refresh
- POST /api/auth/forgot-password
- POST /api/auth/reset-password
""")
    except Exception as e:
        logger.warning(f"Could not write test credentials: {e}")

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
