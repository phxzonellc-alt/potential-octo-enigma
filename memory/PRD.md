# DocIndexer AI - Product Requirements Document

## Original Problem Statement
Build an app that will search, index, allow inquiries and generate report from any PDF file.

## Architecture
- **Frontend**: React + Tailwind CSS + Shadcn UI (port 3000)
- **Backend**: FastAPI + MongoDB + Motor (port 8001)
- **AI**: Emergent LLM Key → Gemini 2.5 Flash (PDF Q&A) + OpenAI GPT-5.2 (Reports)
- **PDF Processing**: PyMuPDF (fitz) for text extraction + PDF generation
- **OCR**: Tesseract + pytesseract + Pillow for scanned document support
- **Auth**: JWT + httpOnly cookies + bcrypt

## Core Requirements (All Implemented)
1. PDF upload & text extraction ✅
2. Bulk PDF upload ✅
3. OCR for scanned/image PDFs ✅
4. Full-text search ✅
5. AI-powered Q&A (Gemini) ✅
6. AI report generation (GPT-5.2) ✅
7. Export reports as PDF ✅
8. User authentication ✅
9. User-friendly Swiss design ✅

## Implementation Timeline
- Phase 1 (Apr 13): Core features - auth, upload, search, AI Q&A, reports
- Phase 2 (Apr 13): Bulk upload + PDF export
- Phase 3 (Apr 13): OCR support for scanned PDFs

## Prioritized Backlog
### P1 (Next)
- Document tagging/categorization
- Report history page
### P2 (Future)
- Team/shared document spaces
- Advanced search filters
