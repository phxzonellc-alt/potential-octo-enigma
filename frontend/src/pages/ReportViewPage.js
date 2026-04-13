import React, { useState, useEffect, useCallback } from 'react';
import { Link, useParams, useNavigate } from 'react-router-dom';
import { Button } from '../components/ui/button';
import { ScrollArea } from '../components/ui/scroll-area';
import {
  ArrowLeft,
  FilePdf,
  Spinner,
  DownloadSimple,
  Clock,
  FileText,
} from '@phosphor-icons/react';
import axios from 'axios';

const API_URL = process.env.REACT_APP_BACKEND_URL;

export default function ReportViewPage() {
  const { reportId } = useParams();
  const navigate = useNavigate();
  
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [downloadingPdf, setDownloadingPdf] = useState(false);

  const fetchReport = useCallback(async () => {
    try {
      const response = await axios.get(`${API_URL}/api/reports/${reportId}`, { withCredentials: true });
      setReport(response.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Report not found');
    } finally {
      setLoading(false);
    }
  }, [reportId]);

  useEffect(() => {
    fetchReport();
  }, [fetchReport]);

  const handleDownload = () => {
    if (!report) return;
    
    const blob = new Blob([report.content], { type: 'text/markdown' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `report-${report.report_type}-${reportId}.md`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  const handleDownloadPdf = async () => {
    if (!report) return;
    setDownloadingPdf(true);
    try {
      const response = await axios.get(`${API_URL}/api/reports/${reportId}/pdf`, {
        withCredentials: true,
        responseType: 'blob',
      });
      const url = URL.createObjectURL(new Blob([response.data], { type: 'application/pdf' }));
      const a = document.createElement('a');
      a.href = url;
      a.download = `report-${report.report_type}-${reportId}.pdf`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (err) {
      console.error('PDF download failed:', err);
      alert('Failed to download PDF. Please try again.');
    } finally {
      setDownloadingPdf(false);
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
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center gap-4">
              <Link
                to="/dashboard"
                className="flex items-center gap-2 text-[#6B7280] hover:text-[#0A0A0A] transition-colors"
                data-testid="back-to-dashboard"
              >
                <ArrowLeft size={20} />
                <span className="hidden sm:inline">Back to Dashboard</span>
              </Link>
            </div>
            <div className="flex items-center gap-2">
              <Button
                onClick={handleDownloadPdf}
                disabled={downloadingPdf}
                className="bg-[#002FA7] hover:bg-[#001d6e] text-white"
                data-testid="download-report-pdf"
              >
                {downloadingPdf ? (
                  <Spinner size={16} className="animate-spin mr-1.5" />
                ) : (
                  <FilePdf size={16} className="mr-1.5" />
                )}
                {downloadingPdf ? 'Generating...' : 'Download PDF'}
              </Button>
              <Button
                onClick={handleDownload}
                variant="outline"
                className="border-[#E5E7EB] hover:bg-[#F3F4F6]"
                data-testid="download-report-md"
              >
                <DownloadSimple size={16} className="mr-1.5" />
                Markdown
              </Button>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Report Header */}
        <div className="mb-8">
          <div className="flex items-center gap-3 mb-4">
            <div className="w-12 h-12 bg-[#002FA7]/10 rounded-sm flex items-center justify-center">
              <FileText size={24} className="text-[#002FA7]" />
            </div>
            <div>
              <h1 className="font-['Chivo'] text-2xl font-bold text-[#0A0A0A] capitalize">
                {report?.report_type} Report
              </h1>
              <div className="flex items-center gap-2 text-sm text-[#6B7280]">
                <Clock size={14} />
                {new Date(report?.created_at).toLocaleDateString('en-US', {
                  month: 'long',
                  day: 'numeric',
                  year: 'numeric',
                  hour: '2-digit',
                  minute: '2-digit'
                })}
              </div>
            </div>
          </div>
          <p className="text-sm text-[#6B7280]">
            Based on {report?.document_ids?.length} document{report?.document_ids?.length !== 1 ? 's' : ''}
          </p>
        </div>

        {/* Report Content */}
        <div className="flat-card p-8">
          <ScrollArea className="h-[calc(100vh-300px)]">
            <div className="markdown-content prose prose-sm max-w-none" data-testid="report-content">
              {report?.content.split('\n').map((line, index) => {
                // Handle headers
                if (line.startsWith('### ')) {
                  return <h3 key={index} className="text-lg font-semibold mt-6 mb-3">{line.replace('### ', '')}</h3>;
                }
                if (line.startsWith('## ')) {
                  return <h2 key={index} className="text-xl font-semibold mt-8 mb-4">{line.replace('## ', '')}</h2>;
                }
                if (line.startsWith('# ')) {
                  return <h1 key={index} className="text-2xl font-bold mt-8 mb-4">{line.replace('# ', '')}</h1>;
                }
                // Handle bullet points
                if (line.startsWith('- ') || line.startsWith('* ')) {
                  return (
                    <div key={index} className="flex gap-2 my-1.5 ml-4">
                      <span className="text-[#002FA7]">•</span>
                      <span>{line.replace(/^[-*] /, '')}</span>
                    </div>
                  );
                }
                // Handle numbered lists
                if (/^\d+\. /.test(line)) {
                  return (
                    <div key={index} className="flex gap-2 my-1.5 ml-4">
                      <span className="text-[#002FA7] font-medium">{line.match(/^\d+/)[0]}.</span>
                      <span>{line.replace(/^\d+\. /, '')}</span>
                    </div>
                  );
                }
                // Handle bold text
                if (line.includes('**')) {
                  const parts = line.split(/\*\*(.*?)\*\*/g);
                  return (
                    <p key={index} className="my-2">
                      {parts.map((part, i) => 
                        i % 2 === 1 ? <strong key={i}>{part}</strong> : part
                      )}
                    </p>
                  );
                }
                // Empty lines
                if (!line.trim()) {
                  return <div key={index} className="h-3" />;
                }
                // Regular paragraphs
                return <p key={index} className="my-2 leading-relaxed">{line}</p>;
              })}
            </div>
          </ScrollArea>
        </div>
      </main>
    </div>
  );
}
