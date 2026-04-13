import React, { useState, useEffect, useCallback } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '../components/ui/dropdown-menu';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from '../components/ui/dialog';
import { ScrollArea } from '../components/ui/scroll-area';
import { Checkbox } from '../components/ui/checkbox';
import {
  FilePdf,
  MagnifyingGlass,
  Upload,
  Files,
  ChartBar,
  User,
  SignOut,
  Plus,
  Trash,
  Eye,
  FileText,
  Clock,
  CaretDown,
  X,
  Spinner,
  Check,
  Scan,
} from '@phosphor-icons/react';
import axios from 'axios';

const API_URL = process.env.REACT_APP_BACKEND_URL;

export default function DashboardPage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState(null);
  const [searching, setSearching] = useState(false);
  
  const [uploadDialogOpen, setUploadDialogOpen] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState('');
  const [uploadProgress, setUploadProgress] = useState({ done: 0, total: 0 });
  
  const [reportDialogOpen, setReportDialogOpen] = useState(false);
  const [selectedDocuments, setSelectedDocuments] = useState([]);
  const [reportType, setReportType] = useState('summary');
  const [generatingReport, setGeneratingReport] = useState(false);

  const fetchDocuments = useCallback(async () => {
    try {
      const response = await axios.get(`${API_URL}/api/documents`, { withCredentials: true });
      setDocuments(response.data);
    } catch (error) {
      console.error('Failed to fetch documents:', error);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchDocuments();
  }, [fetchDocuments]);

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!searchQuery.trim()) {
      setSearchResults(null);
      return;
    }
    
    setSearching(true);
    try {
      const response = await axios.post(
        `${API_URL}/api/search`,
        { query: searchQuery },
        { withCredentials: true }
      );
      setSearchResults(response.data);
    } catch (error) {
      console.error('Search failed:', error);
    } finally {
      setSearching(false);
    }
  };

  const handleUpload = async (e) => {
    const files = Array.from(e.target.files || []);
    if (files.length === 0) return;
    
    const nonPdf = files.filter(f => !f.name.toLowerCase().endsWith('.pdf'));
    if (nonPdf.length > 0) {
      setUploadError(`${nonPdf.length} file(s) skipped — only PDFs are allowed`);
    }
    
    const pdfFiles = files.filter(f => f.name.toLowerCase().endsWith('.pdf'));
    if (pdfFiles.length === 0) {
      setUploadError('No valid PDF files selected');
      return;
    }
    
    setUploading(true);
    setUploadError('');
    setUploadProgress({ done: 0, total: pdfFiles.length });
    
    if (pdfFiles.length === 1) {
      // Single file — use original endpoint
      const formData = new FormData();
      formData.append('file', pdfFiles[0]);
      try {
        await axios.post(`${API_URL}/api/documents/upload`, formData, {
          withCredentials: true,
          headers: { 'Content-Type': 'multipart/form-data' },
        });
        setUploadProgress({ done: 1, total: 1 });
      } catch (error) {
        setUploadError(error.response?.data?.detail || 'Failed to upload document');
      }
    } else {
      // Bulk upload
      const formData = new FormData();
      pdfFiles.forEach(file => formData.append('files', file));
      try {
        const response = await axios.post(`${API_URL}/api/documents/upload-bulk`, formData, {
          withCredentials: true,
          headers: { 'Content-Type': 'multipart/form-data' },
        });
        const { total_uploaded, total_errors, errors } = response.data;
        setUploadProgress({ done: total_uploaded, total: pdfFiles.length });
        if (total_errors > 0) {
          setUploadError(`${total_uploaded} uploaded, ${total_errors} failed: ${errors.map(e => e.filename).join(', ')}`);
        }
      } catch (error) {
        setUploadError(error.response?.data?.detail || 'Failed to upload documents');
      }
    }
    
    await fetchDocuments();
    setUploading(false);
    
    // Auto-close after success if no errors
    if (!uploadError) {
      setTimeout(() => setUploadDialogOpen(false), 800);
    }
    
    // Reset file input
    e.target.value = '';
  };

  const handleDelete = async (documentId) => {
    if (!window.confirm('Are you sure you want to delete this document?')) return;
    
    try {
      await axios.delete(`${API_URL}/api/documents/${documentId}`, { withCredentials: true });
      await fetchDocuments();
    } catch (error) {
      console.error('Failed to delete document:', error);
    }
  };

  const handleGenerateReport = async () => {
    if (selectedDocuments.length === 0) return;
    
    setGeneratingReport(true);
    try {
      const response = await axios.post(
        `${API_URL}/api/report`,
        { document_ids: selectedDocuments, report_type: reportType },
        { withCredentials: true }
      );
      navigate(`/report/${response.data.id}`);
    } catch (error) {
      console.error('Failed to generate report:', error);
      alert(error.response?.data?.detail || 'Failed to generate report');
    } finally {
      setGeneratingReport(false);
    }
  };

  const toggleDocumentSelection = (docId) => {
    setSelectedDocuments(prev => 
      prev.includes(docId) 
        ? prev.filter(id => id !== docId)
        : [...prev, docId]
    );
  };

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const displayedDocuments = searchResults !== null ? searchResults : documents;

  return (
    <div className="min-h-screen bg-white">
      {/* Header */}
      <header className="sticky top-0 z-50 glass-header shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            {/* Logo */}
            <Link to="/dashboard" className="flex items-center gap-2" data-testid="dashboard-logo">
              <div className="w-9 h-9 bg-[#002FA7] rounded-sm flex items-center justify-center">
                <FilePdf size={20} weight="bold" className="text-white" />
              </div>
              <span className="font-['Chivo'] font-bold text-lg text-[#0A0A0A]">DocIndexer</span>
            </Link>

            {/* Search Bar */}
            <form onSubmit={handleSearch} className="hidden md:flex flex-1 max-w-xl mx-8">
              <div className="relative w-full">
                <MagnifyingGlass size={18} className="absolute left-3 top-1/2 -translate-y-1/2 text-[#6B7280]" />
                <Input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Search documents..."
                  className="pl-10 pr-4 h-10 w-full border-[#E5E7EB] focus:border-[#002FA7] focus:ring-[#002FA7] bg-white/80"
                  data-testid="search-input"
                />
                {searchQuery && (
                  <button
                    type="button"
                    onClick={() => { setSearchQuery(''); setSearchResults(null); }}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-[#6B7280] hover:text-[#0A0A0A]"
                    data-testid="clear-search"
                  >
                    <X size={16} />
                  </button>
                )}
              </div>
            </form>

            {/* Actions */}
            <div className="flex items-center gap-3">
              <Button
                onClick={() => setUploadDialogOpen(true)}
                className="bg-[#002FA7] hover:bg-[#001d6e] text-white h-9 px-4 rounded-sm"
                data-testid="upload-button"
              >
                <Plus size={18} className="mr-1.5" />
                Upload
              </Button>

              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <button className="flex items-center gap-2 text-[#0A0A0A] hover:text-[#002FA7] transition-colors" data-testid="user-menu-trigger">
                    <div className="w-8 h-8 rounded-full bg-[#F3F4F6] flex items-center justify-center">
                      <User size={18} className="text-[#6B7280]" />
                    </div>
                    <CaretDown size={14} />
                  </button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end" className="w-48">
                  <div className="px-2 py-1.5">
                    <p className="text-sm font-medium text-[#0A0A0A]">{user?.name}</p>
                    <p className="text-xs text-[#6B7280]">{user?.email}</p>
                  </div>
                  <DropdownMenuSeparator />
                  <DropdownMenuItem onClick={handleLogout} className="text-[#FF3B30] cursor-pointer" data-testid="logout-button">
                    <SignOut size={16} className="mr-2" />
                    Sign out
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
            </div>
          </div>
        </div>
      </header>

      {/* Mobile Search */}
      <div className="md:hidden p-4 border-b border-[#E5E7EB]">
        <form onSubmit={handleSearch}>
          <div className="relative">
            <MagnifyingGlass size={18} className="absolute left-3 top-1/2 -translate-y-1/2 text-[#6B7280]" />
            <Input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search documents..."
              className="pl-10 pr-4 h-10 w-full border-[#E5E7EB]"
              data-testid="mobile-search-input"
            />
          </div>
        </form>
      </div>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Stats */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
          <div className="flat-card p-5" data-testid="stat-documents">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-[#002FA7]/10 rounded-sm flex items-center justify-center">
                <Files size={20} className="text-[#002FA7]" />
              </div>
              <div>
                <p className="text-2xl font-['Chivo'] font-bold text-[#0A0A0A]">{documents.length}</p>
                <p className="text-sm text-[#6B7280]">Documents</p>
              </div>
            </div>
          </div>
          <div className="flat-card p-5" data-testid="stat-pages">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-[#002FA7]/10 rounded-sm flex items-center justify-center">
                <FileText size={20} className="text-[#002FA7]" />
              </div>
              <div>
                <p className="text-2xl font-['Chivo'] font-bold text-[#0A0A0A]">
                  {documents.reduce((acc, doc) => acc + doc.page_count, 0)}
                </p>
                <p className="text-sm text-[#6B7280]">Total Pages</p>
              </div>
            </div>
          </div>
          <div className="flat-card p-5" data-testid="stat-words">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-[#002FA7]/10 rounded-sm flex items-center justify-center">
                <ChartBar size={20} className="text-[#002FA7]" />
              </div>
              <div>
                <p className="text-2xl font-['Chivo'] font-bold text-[#0A0A0A]">
                  {documents.reduce((acc, doc) => acc + doc.word_count, 0).toLocaleString()}
                </p>
                <p className="text-sm text-[#6B7280]">Total Words</p>
              </div>
            </div>
          </div>
        </div>

        {/* Actions Row */}
        <div className="flex items-center justify-between mb-6">
          <h2 className="font-['Chivo'] text-xl font-bold text-[#0A0A0A]">
            {searchResults !== null ? `Search Results (${searchResults.length})` : 'Your Documents'}
          </h2>
          {documents.length > 0 && (
            <Button
              onClick={() => setReportDialogOpen(true)}
              variant="outline"
              className="border-[#E5E7EB] hover:bg-[#F3F4F6] text-[#0A0A0A] h-9 rounded-sm"
              data-testid="generate-report-button"
            >
              <ChartBar size={16} className="mr-1.5" />
              Generate Report
            </Button>
          )}
        </div>

        {/* Documents Grid */}
        {loading ? (
          <div className="flex items-center justify-center py-20">
            <Spinner size={32} className="animate-spin text-[#002FA7]" />
          </div>
        ) : displayedDocuments.length === 0 ? (
          <div className="text-center py-20" data-testid="empty-state">
            <img
              src="https://static.prod-images.emergentagent.com/jobs/ff5a7c15-d9c3-4af3-be62-e367d2518df8/images/b69c75ccb538649e33e72ad81c89c34aca348065f85fce73a0a39412f8e6a11e.png"
              alt="No documents"
              className="w-48 h-48 mx-auto mb-6 opacity-50"
            />
            <h3 className="font-['Chivo'] text-lg font-semibold text-[#0A0A0A] mb-2">
              {searchResults !== null ? 'No matching documents' : 'No documents yet'}
            </h3>
            <p className="text-[#6B7280] mb-6">
              {searchResults !== null 
                ? 'Try a different search term'
                : 'Upload your first PDF to get started'
              }
            </p>
            {searchResults === null && (
              <Button
                onClick={() => setUploadDialogOpen(true)}
                className="bg-[#002FA7] hover:bg-[#001d6e] text-white rounded-sm"
                data-testid="empty-upload-button"
              >
                <Upload size={18} className="mr-2" />
                Upload PDF
              </Button>
            )}
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {displayedDocuments.map((doc) => (
              <div key={doc.id} className="flat-card p-5" data-testid={`document-card-${doc.id}`}>
                <div className="flex items-start gap-4">
                  <div className="w-12 h-12 bg-[#FF3B30]/10 rounded-sm flex items-center justify-center flex-shrink-0">
                    <FilePdf size={24} className="text-[#FF3B30]" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <h3 className="font-medium text-[#0A0A0A] truncate" title={doc.original_filename}>
                      {doc.original_filename}
                    </h3>
                    <div className="flex items-center gap-3 mt-1 text-sm text-[#6B7280]">
                      <span>{doc.page_count} pages</span>
                      <span className="w-1 h-1 rounded-full bg-[#E5E7EB]"></span>
                      <span>{doc.word_count.toLocaleString()} words</span>
                      {doc.ocr_used && (
                        <span className="inline-flex items-center gap-1 px-1.5 py-0.5 bg-[#002FA7]/10 text-[#002FA7] text-xs rounded-sm font-medium" data-testid={`ocr-badge-${doc.id}`}>
                          <Scan size={12} />
                          OCR
                        </span>
                      )}
                    </div>
                    {doc.excerpts && doc.excerpts.length > 0 && (
                      <div className="mt-3 p-2 bg-[#F3F4F6] rounded-sm">
                        <p className="text-xs text-[#6B7280] line-clamp-2">
                          {doc.excerpts[0].text}
                        </p>
                        <p className="text-xs text-[#002FA7] mt-1">Page {doc.excerpts[0].page_number}</p>
                      </div>
                    )}
                    <div className="flex items-center gap-2 mt-3">
                      <Link
                        to={`/document/${doc.id}`}
                        className="flex items-center gap-1.5 text-sm text-[#002FA7] hover:underline"
                        data-testid={`view-document-${doc.id}`}
                      >
                        <Eye size={14} />
                        View
                      </Link>
                      <button
                        onClick={() => handleDelete(doc.id)}
                        className="flex items-center gap-1.5 text-sm text-[#FF3B30] hover:underline ml-4"
                        data-testid={`delete-document-${doc.id}`}
                      >
                        <Trash size={14} />
                        Delete
                      </button>
                    </div>
                  </div>
                </div>
                <div className="flex items-center gap-1.5 mt-4 pt-4 border-t border-[#E5E7EB] text-xs text-[#6B7280]">
                  <Clock size={12} />
                  {new Date(doc.uploaded_at).toLocaleDateString('en-US', {
                    month: 'short',
                    day: 'numeric',
                    year: 'numeric'
                  })}
                </div>
              </div>
            ))}
          </div>
        )}
      </main>

      {/* Upload Dialog */}
      <Dialog open={uploadDialogOpen} onOpenChange={(open) => { setUploadDialogOpen(open); if (!open) { setUploadError(''); setUploadProgress({ done: 0, total: 0 }); } }}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle className="font-['Chivo'] text-xl">Upload Documents</DialogTitle>
          </DialogHeader>
          <div className="py-4">
            {uploadError && (
              <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-sm mb-4 text-sm" data-testid="upload-error">
                {uploadError}
              </div>
            )}
            {uploading && uploadProgress.total > 0 && (
              <div className="mb-4" data-testid="upload-progress">
                <div className="flex justify-between text-sm text-[#6B7280] mb-1">
                  <span>Processing {uploadProgress.total} file{uploadProgress.total > 1 ? 's' : ''}...</span>
                  <span>{uploadProgress.done}/{uploadProgress.total}</span>
                </div>
                <div className="w-full bg-[#E5E7EB] rounded-full h-2">
                  <div
                    className="bg-[#002FA7] h-2 rounded-full transition-all duration-300"
                    style={{ width: `${(uploadProgress.done / uploadProgress.total) * 100}%` }}
                  ></div>
                </div>
              </div>
            )}
            {!uploading && uploadProgress.done > 0 && !uploadError && (
              <div className="bg-green-50 border border-green-200 text-green-700 px-4 py-3 rounded-sm mb-4 text-sm flex items-center gap-2" data-testid="upload-success">
                <Check size={16} weight="bold" />
                {uploadProgress.done} file{uploadProgress.done > 1 ? 's' : ''} uploaded successfully
              </div>
            )}
            <label
              className="flex flex-col items-center justify-center w-full h-40 border-2 border-dashed border-[#E5E7EB] rounded-sm cursor-pointer hover:border-[#002FA7] hover:bg-[#F8F9FA] transition-colors"
              data-testid="upload-dropzone"
            >
              {uploading ? (
                <Spinner size={32} className="animate-spin text-[#002FA7]" />
              ) : (
                <>
                  <Upload size={32} className="text-[#6B7280] mb-2" />
                  <p className="text-sm text-[#6B7280]">Click to select files</p>
                  <p className="text-xs text-[#9CA3AF] mt-1">PDF files only — select multiple files at once</p>
                </>
              )}
              <input
                type="file"
                accept=".pdf"
                multiple
                onChange={handleUpload}
                className="hidden"
                disabled={uploading}
                data-testid="file-input"
              />
            </label>
          </div>
        </DialogContent>
      </Dialog>

      {/* Report Generation Dialog */}
      <Dialog open={reportDialogOpen} onOpenChange={setReportDialogOpen}>
        <DialogContent className="sm:max-w-lg">
          <DialogHeader>
            <DialogTitle className="font-['Chivo'] text-xl">Generate Report</DialogTitle>
          </DialogHeader>
          <div className="py-4">
            <p className="text-sm text-[#6B7280] mb-4">Select documents to include in the report:</p>
            <ScrollArea className="h-60 border border-[#E5E7EB] rounded-sm">
              <div className="p-2">
                {documents.map((doc) => (
                  <label
                    key={doc.id}
                    className="flex items-center gap-3 p-3 rounded-sm hover:bg-[#F3F4F6] cursor-pointer"
                    data-testid={`report-doc-${doc.id}`}
                  >
                    <Checkbox
                      checked={selectedDocuments.includes(doc.id)}
                      onCheckedChange={() => toggleDocumentSelection(doc.id)}
                    />
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-[#0A0A0A] truncate">{doc.original_filename}</p>
                      <p className="text-xs text-[#6B7280]">{doc.page_count} pages</p>
                    </div>
                  </label>
                ))}
              </div>
            </ScrollArea>
            
            <div className="mt-4">
              <p className="text-sm font-medium text-[#0A0A0A] mb-2">Report Type:</p>
              <div className="flex gap-2">
                {['summary', 'detailed', 'comparison'].map((type) => (
                  <button
                    key={type}
                    onClick={() => setReportType(type)}
                    className={`px-4 py-2 text-sm rounded-sm border transition-colors ${
                      reportType === type
                        ? 'bg-[#002FA7] text-white border-[#002FA7]'
                        : 'border-[#E5E7EB] text-[#0A0A0A] hover:bg-[#F3F4F6]'
                    }`}
                    data-testid={`report-type-${type}`}
                  >
                    {type.charAt(0).toUpperCase() + type.slice(1)}
                  </button>
                ))}
              </div>
            </div>

            <div className="flex justify-end gap-3 mt-6">
              <Button
                variant="outline"
                onClick={() => setReportDialogOpen(false)}
                className="border-[#E5E7EB]"
              >
                Cancel
              </Button>
              <Button
                onClick={handleGenerateReport}
                disabled={selectedDocuments.length === 0 || generatingReport}
                className="bg-[#002FA7] hover:bg-[#001d6e] text-white"
                data-testid="confirm-generate-report"
              >
                {generatingReport ? (
                  <>
                    <Spinner size={16} className="animate-spin mr-2" />
                    Generating...
                  </>
                ) : (
                  'Generate Report'
                )}
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
}
