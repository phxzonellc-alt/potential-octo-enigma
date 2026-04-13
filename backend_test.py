#!/usr/bin/env python3
"""
Backend API Testing for PDF Indexer AI
Tests all endpoints with proper authentication flow
"""

import requests
import sys
import os
import tempfile
from datetime import datetime
from pathlib import Path

class PDFIndexerAPITester:
    def __init__(self, base_url="https://doc-indexer-ai.preview.emergentagent.com"):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({'Content-Type': 'application/json'})
        self.tests_run = 0
        self.tests_passed = 0
        self.user_data = None
        self.uploaded_doc_id = None
        self.scanned_doc_id = None  # For OCR testing
        self.report_id = None

    def log(self, message):
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {message}")

    def run_test(self, name, method, endpoint, expected_status, data=None, files=None, cookies=None):
        """Run a single API test"""
        url = f"{self.base_url}/api/{endpoint}"
        
        self.tests_run += 1
        self.log(f"🔍 Testing {name}...")
        
        try:
            if method == 'GET':
                response = self.session.get(url)
            elif method == 'POST':
                if files:
                    # For file uploads, don't set Content-Type header
                    response = self.session.post(url, files=files)
                else:
                    response = self.session.post(url, json=data)
            elif method == 'DELETE':
                response = self.session.delete(url)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                self.log(f"✅ {name} - Status: {response.status_code}")
                try:
                    return True, response.json()
                except:
                    return True, {}
            else:
                self.log(f"❌ {name} - Expected {expected_status}, got {response.status_code}")
                try:
                    error_detail = response.json().get('detail', 'No detail')
                    self.log(f"   Error: {error_detail}")
                except:
                    self.log(f"   Response: {response.text[:200]}")
                return False, {}

        except Exception as e:
            self.log(f"❌ {name} - Error: {str(e)}")
            return False, {}

    def test_health_check(self):
        """Test API health check"""
        success, response = self.run_test(
            "Health Check",
            "GET",
            "",
            200
        )
        return success

    def test_register(self):
        """Test user registration"""
        timestamp = datetime.now().strftime('%H%M%S')
        test_user = {
            "email": f"test_user_{timestamp}@example.com",
            "password": "TestPass123!",
            "name": f"Test User {timestamp}"
        }
        
        success, response = self.run_test(
            "User Registration",
            "POST",
            "auth/register",
            200,
            data=test_user
        )
        
        if success and response:
            self.user_data = {**test_user, **response}
            self.log(f"   Registered user: {response.get('email')}")
        
        return success

    def test_login_admin(self):
        """Test admin login"""
        admin_creds = {
            "email": "admin@example.com",
            "password": "admin123"
        }
        
        success, response = self.run_test(
            "Admin Login",
            "POST",
            "auth/login",
            200,
            data=admin_creds
        )
        
        if success and response:
            self.user_data = {**admin_creds, **response}
            self.log(f"   Logged in as: {response.get('email')} (role: {response.get('role')})")
        
        return success

    def test_auth_me(self):
        """Test getting current user info"""
        success, response = self.run_test(
            "Get Current User",
            "GET",
            "auth/me",
            200
        )
        return success

    def test_document_upload(self):
        """Test PDF document upload (text-based PDF)"""
        # Create a simple test PDF content with substantial text
        pdf_content = b"""%PDF-1.4
1 0 obj
<<
/Type /Catalog
/Pages 2 0 R
>>
endobj

2 0 obj
<<
/Type /Pages
/Kids [3 0 R]
/Count 1
>>
endobj

3 0 obj
<<
/Type /Page
/Parent 2 0 R
/MediaBox [0 0 612 792]
/Contents 4 0 R
>>
endobj

4 0 obj
<<
/Length 200
>>
stream
BT
/F1 12 Tf
72 720 Td
(This is a test PDF document with enough text content) Tj
0 -20 Td
(to ensure that OCR is NOT triggered because there) Tj
0 -20 Td
(are more than five words of embedded text in this) Tj
0 -20 Td
(document which should prevent OCR processing.) Tj
ET
endstream
endobj

xref
0 5
0000000000 65535 f 
0000000009 00000 n 
0000000058 00000 n 
0000000115 00000 n 
0000000206 00000 n 
trailer
<<
/Size 5
/Root 1 0 R
>>
startxref
450
%%EOF"""
        
        # Create temporary PDF file
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp_file:
            tmp_file.write(pdf_content)
            tmp_file_path = tmp_file.name
        
        try:
            with open(tmp_file_path, 'rb') as pdf_file:
                files = {'file': ('test_text_document.pdf', pdf_file, 'application/pdf')}
                
                # Remove Content-Type header for file uploads
                original_headers = self.session.headers.copy()
                if 'Content-Type' in self.session.headers:
                    del self.session.headers['Content-Type']
                
                success, response = self.run_test(
                    "Document Upload (Text PDF)",
                    "POST",
                    "documents/upload",
                    200,
                    files=files
                )
                
                # Restore headers
                self.session.headers = original_headers
                
                if success and response:
                    self.uploaded_doc_id = response.get('id')
                    ocr_used = response.get('ocr_used', False)
                    self.log(f"   Uploaded document ID: {self.uploaded_doc_id}")
                    self.log(f"   OCR used: {ocr_used} (should be False for text PDF)")
                    
                    # Verify OCR was NOT used for text-based PDF
                    if not ocr_used:
                        self.log("   ✅ Correctly identified as text-based PDF (no OCR)")
                    else:
                        self.log("   ❌ OCR was used on text-based PDF (unexpected)")
                
                return success
        finally:
            # Clean up temp file
            try:
                os.unlink(tmp_file_path)
            except:
                pass

    def test_ocr_scanned_upload(self):
        """Test uploading a scanned/image-only PDF that should trigger OCR"""
        try:
            import fitz  # PyMuPDF
            from PIL import Image, ImageDraw, ImageFont
            import io
            
            # Create an image-only PDF (no embedded text)
            doc = fitz.open()
            page = doc.new_page(width=612, height=792)
            
            # Create an image with text (simulating a scanned document)
            img = Image.new('RGB', (600, 800), color='white')
            draw = ImageDraw.Draw(img)
            
            # Try to use a basic font, fallback to default if not available
            try:
                font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 24)
            except:
                font = ImageFont.load_default()
            
            # Draw text on image (this will be "scanned" text that needs OCR)
            draw.text((50, 100), "SCANNED DOCUMENT TEST", fill='black', font=font)
            draw.text((50, 150), "This is a simulated scanned PDF", fill='black', font=font)
            draw.text((50, 200), "with image-based text that should", fill='black', font=font)
            draw.text((50, 250), "trigger OCR processing.", fill='black', font=font)
            
            # Convert PIL image to bytes
            img_bytes = io.BytesIO()
            img.save(img_bytes, format='PNG')
            img_bytes.seek(0)
            
            # Insert image into PDF page (no text layer)
            page.insert_image(fitz.Rect(0, 0, 612, 792), stream=img_bytes.getvalue())
            
            # Save to temporary file
            with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp_file:
                doc.save(tmp_file.name)
                tmp_file_path = tmp_file.name
            
            doc.close()
            
            # Upload the scanned PDF
            with open(tmp_file_path, 'rb') as pdf_file:
                files = {'file': ('scanned_test_document.pdf', pdf_file, 'application/pdf')}
                
                # Remove Content-Type header for file uploads
                original_headers = self.session.headers.copy()
                if 'Content-Type' in self.session.headers:
                    del self.session.headers['Content-Type']
                
                success, response = self.run_test(
                    "OCR Scanned PDF Upload",
                    "POST",
                    "documents/upload",
                    200,
                    files=files
                )
                
                # Restore headers
                self.session.headers = original_headers
                
                if success and response:
                    doc_id = response.get('id')
                    ocr_used = response.get('ocr_used', False)
                    word_count = response.get('word_count', 0)
                    self.log(f"   Scanned document ID: {doc_id}")
                    self.log(f"   OCR used: {ocr_used} (should be True for scanned PDF)")
                    self.log(f"   Words extracted: {word_count}")
                    
                    # Verify OCR was used for image-only PDF
                    if ocr_used:
                        self.log("   ✅ Correctly identified as scanned PDF (OCR used)")
                        # Store this for search testing
                        self.scanned_doc_id = doc_id
                    else:
                        self.log("   ❌ OCR was NOT used on scanned PDF (unexpected)")
                
                return success
            
        except ImportError as e:
            self.log(f"❌ OCR Scanned PDF Upload - Missing dependencies: {e}")
            self.tests_run += 1
            return False
        except Exception as e:
            self.log(f"❌ OCR Scanned PDF Upload - Error: {e}")
            self.tests_run += 1
            return False
        finally:
            # Clean up temp file
            try:
                os.unlink(tmp_file_path)
            except:
                pass

    def test_bulk_upload(self):
        """Test bulk PDF document upload"""
        # Create multiple test PDF files with substantial text
        pdf_content = b"""%PDF-1.4
1 0 obj
<<
/Type /Catalog
/Pages 2 0 R
>>
endobj

2 0 obj
<<
/Type /Pages
/Kids [3 0 R]
/Count 1
>>
endobj

3 0 obj
<<
/Type /Page
/Parent 2 0 R
/MediaBox [0 0 612 792]
/Contents 4 0 R
>>
endobj

4 0 obj
<<
/Length 150
>>
stream
BT
/F1 12 Tf
72 720 Td
(Bulk Test PDF Document with sufficient text content) Tj
0 -20 Td
(to ensure OCR is not triggered during bulk upload) Tj
0 -20 Td
(testing of the document processing system.) Tj
ET
endstream
endobj

xref
0 5
0000000000 65535 f 
0000000009 00000 n 
0000000058 00000 n 
0000000115 00000 n 
0000000206 00000 n 
trailer
<<
/Size 5
/Root 1 0 R
>>
startxref
400
%%EOF"""
        
        # Create temporary PDF files
        temp_files = []
        try:
            for i in range(2):  # Create 2 test PDFs for bulk upload
                tmp_file = tempfile.NamedTemporaryFile(suffix=f'_bulk_{i}.pdf', delete=False)
                tmp_file.write(pdf_content)
                tmp_file.close()
                temp_files.append(tmp_file.name)
            
            # Prepare files for bulk upload
            files = []
            for i, file_path in enumerate(temp_files):
                files.append(('files', (f'bulk_test_{i}.pdf', open(file_path, 'rb'), 'application/pdf')))
            
            # Remove Content-Type header for file uploads
            original_headers = self.session.headers.copy()
            if 'Content-Type' in self.session.headers:
                del self.session.headers['Content-Type']
            
            success, response = self.run_test(
                "Bulk Document Upload",
                "POST",
                "documents/upload-bulk",
                200,
                files=files
            )
            
            # Restore headers
            self.session.headers = original_headers
            
            if success and response:
                uploaded = response.get('uploaded', [])
                errors = response.get('errors', [])
                self.log(f"   Bulk upload: {len(uploaded)} uploaded, {len(errors)} errors")
                
                # Check OCR usage in bulk upload
                for doc in uploaded:
                    ocr_used = doc.get('ocr_used', False)
                    self.log(f"   - {doc.get('original_filename')}: OCR used = {ocr_used}")
                
                if uploaded:
                    self.uploaded_doc_id = uploaded[0].get('id')  # Use first uploaded doc for other tests
                    self.log(f"   Using bulk uploaded document ID: {self.uploaded_doc_id}")
            
            return success
        finally:
            # Close file handles
            for file_tuple in files:
                try:
                    file_tuple[1].close()
                except:
                    pass
            # Clean up temp files
            for file_path in temp_files:
                try:
                    os.unlink(file_path)
                except:
                    pass

    def test_get_documents(self):
        """Test getting user documents"""
        success, response = self.run_test(
            "Get Documents",
            "GET",
            "documents",
            200
        )
        
        if success and response:
            self.log(f"   Found {len(response)} documents")
            # If we have documents but no uploaded_doc_id, use the first one
            if response and not self.uploaded_doc_id:
                self.uploaded_doc_id = response[0].get('id')
                self.log(f"   Using existing document ID: {self.uploaded_doc_id}")
        
        return success

    def test_get_document_detail(self):
        """Test getting specific document details"""
        if not self.uploaded_doc_id:
            self.log("❌ Get Document Detail - No uploaded document ID")
            self.tests_run += 1
            return False
        
        success, response = self.run_test(
            "Get Document Detail",
            "GET",
            f"documents/{self.uploaded_doc_id}",
            200
        )
        
        if success and response:
            self.log(f"   Document: {response.get('original_filename')} ({response.get('page_count')} pages)")
        
        return success

    def test_search_ocr_documents(self):
        """Test searching OCR'd documents"""
        # Search for text that should be found in OCR'd documents
        search_query = {
            "query": "scanned document"
        }
        
        success, response = self.run_test(
            "Search OCR Documents",
            "POST",
            "search",
            200,
            data=search_query
        )
        
        if success and response:
            self.log(f"   Found {len(response)} search results for 'scanned document'")
            
            # Check if any results are from OCR'd documents
            ocr_results = [doc for doc in response if hasattr(self, 'scanned_doc_id') and doc.get('id') == self.scanned_doc_id]
            if ocr_results:
                self.log("   ✅ Successfully found OCR'd document in search results")
            else:
                self.log("   ⚠️  No OCR'd documents found in search results")
        
        return success

    def test_ai_inquiry_ocr(self):
        """Test AI inquiry on OCR'd document"""
        # Use scanned document if available, otherwise use any uploaded document
        doc_id = getattr(self, 'scanned_doc_id', self.uploaded_doc_id)
        
        if not doc_id:
            self.log("❌ AI Inquiry OCR - No document ID available")
            self.tests_run += 1
            return False
        
        inquiry_data = {
            "document_id": doc_id,
            "question": "What type of document is this and what does it contain?"
        }
        
        success, response = self.run_test(
            "AI Inquiry on OCR Document",
            "POST",
            "inquiry",
            200,
            data=inquiry_data
        )
        
        if success and response:
            answer = response.get('answer', '')
            self.log(f"   AI Answer: {answer[:150]}{'...' if len(answer) > 150 else ''}")
            
            # Check if the AI can understand OCR'd content
            if 'scanned' in answer.lower() or 'document' in answer.lower():
                self.log("   ✅ AI successfully processed OCR'd document content")
            else:
                self.log("   ⚠️  AI response may not reflect OCR'd content")
        
        return success

    def test_ai_inquiry(self):
        """Test AI inquiry on document"""
        if not self.uploaded_doc_id:
            self.log("❌ AI Inquiry - No uploaded document ID")
            self.tests_run += 1
            return False
        
        inquiry_data = {
            "document_id": self.uploaded_doc_id,
            "question": "What is this document about?"
        }
        
        success, response = self.run_test(
            "AI Inquiry",
            "POST",
            "inquiry",
            200,
            data=inquiry_data
        )
        
        if success and response:
            answer = response.get('answer', '')
            self.log(f"   AI Answer: {answer[:100]}{'...' if len(answer) > 100 else ''}")
        
        return success

    def test_get_inquiries(self):
        """Test getting document inquiries"""
        if not self.uploaded_doc_id:
            self.log("❌ Get Inquiries - No uploaded document ID")
            self.tests_run += 1
            return False
        
        success, response = self.run_test(
            "Get Inquiries",
            "GET",
            f"inquiry/{self.uploaded_doc_id}",
            200
        )
        
        if success and response:
            self.log(f"   Found {len(response)} inquiries")
        
        return success

    def test_generate_report(self):
        """Test report generation"""
        if not self.uploaded_doc_id:
            self.log("❌ Generate Report - No uploaded document ID")
            self.tests_run += 1
            return False
        
        report_data = {
            "document_ids": [self.uploaded_doc_id],
            "report_type": "summary"
        }
        
        success, response = self.run_test(
            "Generate Report",
            "POST",
            "report",
            200,
            data=report_data
        )
        
        if success and response:
            content = response.get('content', '')
            self.report_id = response.get('id')  # Store report ID for PDF export test
            self.log(f"   Report generated: {content[:100]}{'...' if len(content) > 100 else ''}")
            self.log(f"   Report ID: {self.report_id}")
        
        return success

    def test_export_report_pdf(self):
        """Test PDF export of report"""
        if not self.report_id:
            self.log("❌ Export Report PDF - No report ID")
            self.tests_run += 1
            return False
        
        url = f"{self.base_url}/api/reports/{self.report_id}/pdf"
        
        self.tests_run += 1
        self.log(f"🔍 Testing Export Report PDF...")
        
        try:
            response = self.session.get(url)
            
            success = response.status_code == 200
            if success:
                self.tests_passed += 1
                self.log(f"✅ Export Report PDF - Status: {response.status_code}")
                
                # Check if response is actually a PDF
                content_type = response.headers.get('content-type', '')
                if 'application/pdf' in content_type:
                    self.log(f"   PDF Content-Type: {content_type}")
                    self.log(f"   PDF Size: {len(response.content)} bytes")
                    
                    # Basic PDF validation - check for PDF header
                    if response.content.startswith(b'%PDF'):
                        self.log("   ✅ Valid PDF format detected")
                        return True
                    else:
                        self.log("   ❌ Invalid PDF format - missing PDF header")
                        return False
                else:
                    self.log(f"   ❌ Wrong content type: {content_type}")
                    return False
            else:
                self.log(f"❌ Export Report PDF - Expected 200, got {response.status_code}")
                try:
                    error_detail = response.json().get('detail', 'No detail')
                    self.log(f"   Error: {error_detail}")
                except:
                    self.log(f"   Response: {response.text[:200]}")
                return False

        except Exception as e:
            self.log(f"❌ Export Report PDF - Error: {str(e)}")
            return False

    def test_get_reports(self):
        """Test getting user reports"""
        success, response = self.run_test(
            "Get Reports",
            "GET",
            "reports",
            200
        )
        
        if success and response:
            self.log(f"   Found {len(response)} reports")
        
        return success

    def test_delete_document(self):
        """Test document deletion"""
        if not self.uploaded_doc_id:
            self.log("❌ Delete Document - No uploaded document ID")
            self.tests_run += 1
            return False
        
        success, response = self.run_test(
            "Delete Document",
            "DELETE",
            f"documents/{self.uploaded_doc_id}",
            200
        )
        
        return success

    def test_logout(self):
        """Test user logout"""
        success, response = self.run_test(
            "User Logout",
            "POST",
            "auth/logout",
            200
        )
        return success

    def run_all_tests(self):
        """Run all API tests in sequence"""
        self.log("🚀 Starting PDF Indexer AI API Tests")
        self.log(f"📍 Testing against: {self.base_url}")
        
        # Test sequence
        tests = [
            self.test_health_check,
            self.test_login_admin,
            self.test_auth_me,
            self.test_document_upload,
            self.test_ocr_scanned_upload,
            self.test_bulk_upload,
            self.test_get_documents,
            self.test_get_document_detail,
            self.test_search_ocr_documents,
            self.test_ai_inquiry_ocr,
            self.test_get_inquiries,
            self.test_generate_report,
            self.test_export_report_pdf,
            self.test_get_reports,
            self.test_delete_document,
            self.test_logout
        ]
        
        for test in tests:
            try:
                test()
            except Exception as e:
                self.log(f"❌ {test.__name__} - Exception: {str(e)}")
                self.tests_run += 1
        
        # Print summary
        self.log("\n" + "="*50)
        self.log(f"📊 Test Results: {self.tests_passed}/{self.tests_run} passed")
        success_rate = (self.tests_passed / self.tests_run * 100) if self.tests_run > 0 else 0
        self.log(f"📈 Success Rate: {success_rate:.1f}%")
        
        if self.tests_passed == self.tests_run:
            self.log("🎉 All tests passed!")
            return 0
        else:
            self.log("⚠️  Some tests failed")
            return 1

def main():
    tester = PDFIndexerAPITester()
    return tester.run_all_tests()

if __name__ == "__main__":
    sys.exit(main())