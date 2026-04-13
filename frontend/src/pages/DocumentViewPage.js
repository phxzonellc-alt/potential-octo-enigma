import React, { useState, useEffect, useCallback } from 'react';
import { Link, useParams, useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { ScrollArea } from '../components/ui/scroll-area';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import {
  FilePdf,
  ArrowLeft,
  PaperPlaneTilt,
  Robot,
  User,
  Spinner,
  FileText,
  Clock,
  ChatCircle,
  ChartBar,
  Trash,
  Scan,
} from '@phosphor-icons/react';
import axios from 'axios';

const API_URL = process.env.REACT_APP_BACKEND_URL;

export default function DocumentViewPage() {
  const { documentId } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  
  const [document, setDocument] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  
  const [question, setQuestion] = useState('');
  const [asking, setAsking] = useState(false);
  const [inquiries, setInquiries] = useState([]);
  const [currentAnswer, setCurrentAnswer] = useState(null);

  const fetchDocument = useCallback(async () => {
    try {
      const response = await axios.get(`${API_URL}/api/documents/${documentId}`, { withCredentials: true });
      setDocument(response.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Document not found');
    } finally {
      setLoading(false);
    }
  }, [documentId]);

  const fetchInquiries = useCallback(async () => {
    try {
      const response = await axios.get(`${API_URL}/api/inquiry/${documentId}`, { withCredentials: true });
      setInquiries(response.data);
    } catch (err) {
      console.error('Failed to fetch inquiries:', err);
    }
  }, [documentId]);

  useEffect(() => {
    fetchDocument();
    fetchInquiries();
  }, [fetchDocument, fetchInquiries]);

  const handleAskQuestion = async (e) => {
    e.preventDefault();
    if (!question.trim()) return;
    
    setAsking(true);
    setCurrentAnswer(null);
    
    try {
      const response = await axios.post(
        `${API_URL}/api/inquiry`,
        { document_id: documentId, question },
        { withCredentials: true }
      );
      setCurrentAnswer(response.data);
      setQuestion('');
      await fetchInquiries();
    } catch (err) {
      setCurrentAnswer({ error: err.response?.data?.detail || 'Failed to get answer' });
    } finally {
      setAsking(false);
    }
  };

  const handleDelete = async () => {
    if (!window.confirm('Are you sure you want to delete this document?')) return;
    
    try {
      await axios.delete(`${API_URL}/api/documents/${documentId}`, { withCredentials: true });
      navigate('/dashboard');
    } catch (err) {
      console.error('Failed to delete document:', err);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-white flex items-center justify-center">
        <Spinner size={32} className="animate-spin text-[#002FA7]" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-white flex flex-col items-center justify-center">
        <p className="text-[#FF3B30] mb-4">{error}</p>
        <Link to="/dashboard" className="text-[#002FA7] hover:underline">
          Back to Dashboard
        </Link>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-white">
      {/* Header */}
      <header className="sticky top-0 z-50 glass-header shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center gap-4">
              <Link
                to="/dashboard"
                className="flex items-center gap-2 text-[#6B7280] hover:text-[#0A0A0A] transition-colors"
                data-testid="back-to-dashboard"
              >
                <ArrowLeft size={20} />
                <span className="hidden sm:inline">Back</span>
              </Link>
              <div className="h-6 w-px bg-[#E5E7EB]"></div>
              <div className="flex items-center gap-2">
                <div className="w-8 h-8 bg-[#FF3B30]/10 rounded-sm flex items-center justify-center">
                  <FilePdf size={18} className="text-[#FF3B30]" />
                </div>
                <span className="font-medium text-[#0A0A0A] truncate max-w-[200px] sm:max-w-[300px]">
                  {document?.original_filename}
                </span>
                {document?.ocr_used && (
                  <span className="inline-flex items-center gap-1 px-2 py-0.5 bg-[#002FA7]/10 text-[#002FA7] text-xs rounded-sm font-medium" data-testid="ocr-badge">
                    <Scan size={12} />
                    OCR Scanned
                  </span>
                )}
              </div>
            </div>
            <Button
              onClick={handleDelete}
              variant="outline"
              className="border-[#FF3B30] text-[#FF3B30] hover:bg-[#FF3B30] hover:text-white"
              data-testid="delete-document-button"
            >
              <Trash size={16} className="mr-1.5" />
              Delete
            </Button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Document Info & Content */}
          <div className="lg:col-span-2">
            {/* Stats */}
            <div className="grid grid-cols-3 gap-4 mb-6">
              <div className="flat-card p-4">
                <div className="flex items-center gap-3">
                  <FileText size={20} className="text-[#002FA7]" />
                  <div>
                    <p className="text-lg font-['Chivo'] font-bold text-[#0A0A0A]">{document?.page_count}</p>
                    <p className="text-xs text-[#6B7280]">Pages</p>
                  </div>
                </div>
              </div>
              <div className="flat-card p-4">
                <div className="flex items-center gap-3">
                  <ChartBar size={20} className="text-[#002FA7]" />
                  <div>
                    <p className="text-lg font-['Chivo'] font-bold text-[#0A0A0A]">{document?.word_count.toLocaleString()}</p>
                    <p className="text-xs text-[#6B7280]">Words</p>
                  </div>
                </div>
              </div>
              <div className="flat-card p-4">
                <div className="flex items-center gap-3">
                  <Clock size={20} className="text-[#002FA7]" />
                  <div>
                    <p className="text-lg font-['Chivo'] font-bold text-[#0A0A0A]">
                      {new Date(document?.uploaded_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}
                    </p>
                    <p className="text-xs text-[#6B7280]">Uploaded</p>
                  </div>
                </div>
              </div>
            </div>

            {/* Document Content */}
            <div className="flat-card">
              <Tabs defaultValue="content" className="w-full">
                <TabsList className="w-full justify-start border-b border-[#E5E7EB] rounded-none h-12 bg-transparent px-4">
                  <TabsTrigger
                    value="content"
                    className="data-[state=active]:border-b-2 data-[state=active]:border-[#002FA7] data-[state=active]:text-[#002FA7] rounded-none"
                    data-testid="tab-content"
                  >
                    Content
                  </TabsTrigger>
                  <TabsTrigger
                    value="pages"
                    className="data-[state=active]:border-b-2 data-[state=active]:border-[#002FA7] data-[state=active]:text-[#002FA7] rounded-none"
                    data-testid="tab-pages"
                  >
                    By Page
                  </TabsTrigger>
                </TabsList>
                <TabsContent value="content" className="p-6">
                  <ScrollArea className="h-[500px]">
                    <div className="prose prose-sm max-w-none text-[#0A0A0A] whitespace-pre-wrap" data-testid="document-content">
                      {document?.full_text}
                    </div>
                  </ScrollArea>
                </TabsContent>
                <TabsContent value="pages" className="p-6">
                  <ScrollArea className="h-[500px]">
                    <div className="space-y-6">
                      {document?.pages?.map((page) => (
                        <div key={page.page_number} className="border-b border-[#E5E7EB] pb-6 last:border-0">
                          <div className="flex items-center gap-2 mb-3">
                            <span className="px-2 py-1 bg-[#002FA7] text-white text-xs font-medium rounded-sm">
                              Page {page.page_number}
                            </span>
                          </div>
                          <p className="text-sm text-[#0A0A0A] whitespace-pre-wrap">{page.text}</p>
                        </div>
                      ))}
                    </div>
                  </ScrollArea>
                </TabsContent>
              </Tabs>
            </div>
          </div>

          {/* AI Inquiry Panel */}
          <div className="lg:col-span-1">
            <div className="flat-card h-full flex flex-col">
              <div className="p-4 border-b border-[#E5E7EB]">
                <div className="flex items-center gap-2">
                  <ChatCircle size={20} className="text-[#002FA7]" />
                  <h2 className="font-['Chivo'] font-semibold text-[#0A0A0A]">Ask AI</h2>
                </div>
                <p className="text-xs text-[#6B7280] mt-1">Ask questions about this document</p>
              </div>

              {/* Chat History */}
              <ScrollArea className="flex-1 p-4">
                <div className="space-y-4">
                  {inquiries.length === 0 && !currentAnswer && (
                    <div className="text-center py-8">
                      <Robot size={40} className="mx-auto text-[#E5E7EB] mb-3" />
                      <p className="text-sm text-[#6B7280]">Ask a question to get started</p>
                    </div>
                  )}

                  {/* Previous Inquiries */}
                  {inquiries.map((inq, index) => (
                    <div key={inq.id || index} className="space-y-3">
                      {/* Question */}
                      <div className="flex justify-end">
                        <div className="max-w-[85%] bg-[#002FA7] text-white px-4 py-3 rounded-lg rounded-br-none">
                          <p className="text-sm">{inq.question}</p>
                        </div>
                      </div>
                      {/* Answer */}
                      <div className="flex justify-start">
                        <div className="max-w-[85%] bg-[#F3F4F6] text-[#0A0A0A] px-4 py-3 rounded-lg rounded-bl-none">
                          <div className="flex items-center gap-2 mb-2">
                            <Robot size={16} className="text-[#002FA7]" />
                            <span className="text-xs font-medium text-[#002FA7]">AI</span>
                          </div>
                          <p className="text-sm whitespace-pre-wrap">{inq.answer}</p>
                        </div>
                      </div>
                    </div>
                  ))}

                  {/* Current Answer */}
                  {currentAnswer && (
                    <div className="flex justify-start">
                      <div className={`max-w-[85%] px-4 py-3 rounded-lg rounded-bl-none ${currentAnswer.error ? 'bg-red-50 text-[#FF3B30]' : 'bg-[#F3F4F6] text-[#0A0A0A]'}`}>
                        {!currentAnswer.error && (
                          <div className="flex items-center gap-2 mb-2">
                            <Robot size={16} className="text-[#002FA7]" />
                            <span className="text-xs font-medium text-[#002FA7]">AI</span>
                          </div>
                        )}
                        <p className="text-sm whitespace-pre-wrap">{currentAnswer.error || currentAnswer.answer}</p>
                      </div>
                    </div>
                  )}

                  {/* Loading */}
                  {asking && (
                    <div className="flex justify-start">
                      <div className="bg-[#F3F4F6] px-4 py-3 rounded-lg rounded-bl-none">
                        <div className="flex items-center gap-2">
                          <Spinner size={16} className="animate-spin text-[#002FA7]" />
                          <span className="text-sm text-[#6B7280]">Thinking...</span>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              </ScrollArea>

              {/* Input */}
              <form onSubmit={handleAskQuestion} className="p-4 border-t border-[#E5E7EB]">
                <div className="flex gap-2">
                  <Input
                    value={question}
                    onChange={(e) => setQuestion(e.target.value)}
                    placeholder="Ask about this document..."
                    className="flex-1 h-10 border-[#E5E7EB] focus:border-[#002FA7]"
                    disabled={asking}
                    data-testid="inquiry-input"
                  />
                  <Button
                    type="submit"
                    disabled={!question.trim() || asking}
                    className="bg-[#002FA7] hover:bg-[#001d6e] text-white h-10 w-10 p-0"
                    data-testid="send-inquiry-button"
                  >
                    <PaperPlaneTilt size={18} />
                  </Button>
                </div>
              </form>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
