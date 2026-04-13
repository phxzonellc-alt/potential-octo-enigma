# DocIndexer AI - Product Requirements Document

## Original Problem Statement
Build an app that will search, index, allow inquiries and generate report from any PDF file.

## Architecture
- **Frontend**: React + Tailwind CSS + Shadcn UI (port 3000)
- **Backend**: FastAPI + MongoDB + Motor (port 8001)
- **AI**: Emergent LLM Key → Gemini 2.5 Flash (PDF Q&A) + OpenAI GPT-5.2 (Reports)
- **PDF Processing**: PyMuPDF (fitz) for text extraction
- **Auth**: JWT + httpOnly cookies + bcrypt

## User Personas
- **Document analyst** — uploads PDFs, searches content, generates reports
- **Researcher** — asks AI questions about document content
- **Admin** — manages platform (seeded account)

## Core Requirements
1. PDF upload & text extraction ✅
2. Full-text search across all documents ✅
3. AI-powered Q&A (Gemini with PDF attachment) ✅
4. AI report generation (summary/detailed/comparison via GPT-5.2) ✅
5. User authentication (JWT, register/login/logout) ✅
6. Document management (CRUD) ✅
7. User-friendly Swiss design ✅

## What's Been Implemented (April 13, 2026)
- Full auth system with JWT, brute force protection, admin seeding
- PDF upload with PyMuPDF text extraction and indexing
- Full-text search with keyword matching and page-level excerpts
- AI Q&A using Gemini 2.5 Flash with direct PDF file attachment
- Report generation using GPT-5.2 (summary, detailed, comparison)
- Landing page, login, register, dashboard, document view, report view
- Swiss/High-Contrast design with Chivo + IBM Plex Sans, International Klein Blue brand
- Phosphor Icons, Crystal Glass header, flat card components

## Prioritized Backlog
### P0 (Done)
- All core features implemented and tested

### P1 (Next)
- OCR support for scanned PDFs (Tesseract/pytesseract)
- Bulk PDF upload
- Export reports as PDF
- Document tagging/categorization

### P2 (Future)
- Team/shared document spaces
- API rate limiting
- Document version history
- Advanced search filters (date, page range)
