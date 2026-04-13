# DocIndexer AI - Product Requirements Document

## Original Problem Statement
Build an app that will search, index, allow inquiries and generate report from any PDF file.

## Architecture
- **Frontend**: React + Tailwind CSS + Shadcn UI (port 3000)
- **Backend**: FastAPI + MongoDB + Motor (port 8001)
- **AI**: Emergent LLM Key → Gemini 2.5 Flash (PDF Q&A) + OpenAI GPT-5.2 (Reports)
- **PDF Processing**: PyMuPDF (fitz) for text extraction + PDF generation
- **Auth**: JWT + httpOnly cookies + bcrypt

## User Personas
- **Document analyst** — uploads PDFs, searches content, generates reports
- **Researcher** — asks AI questions about document content
- **Admin** — manages platform (seeded account)

## Core Requirements (All Implemented)
1. PDF upload & text extraction ✅
2. Bulk PDF upload (multiple files at once) ✅
3. Full-text search across all documents ✅
4. AI-powered Q&A (Gemini with PDF attachment) ✅
5. AI report generation (summary/detailed/comparison via GPT-5.2) ✅
6. Export reports as downloadable PDFs ✅
7. User authentication (JWT, register/login/logout) ✅
8. Document management (CRUD) ✅
9. User-friendly Swiss design ✅

## What's Been Implemented
### Phase 1 (April 13, 2026)
- Full auth system, PDF upload/extraction, search, AI Q&A, report generation, all UI pages

### Phase 2 (April 13, 2026)
- Bulk PDF upload endpoint + multi-file UI
- Report PDF export with formatted layout (headings, bullets, branding)

## Prioritized Backlog
### P1 (Next)
- OCR support for scanned PDFs (Tesseract/pytesseract)
- Document tagging/categorization
- Report history page

### P2 (Future)
- Team/shared document spaces
- Advanced search filters (date, page range)
- Document version history
