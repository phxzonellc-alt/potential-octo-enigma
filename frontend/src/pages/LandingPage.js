import React from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { Button } from '../components/ui/button';
import {
  FilePdf,
  MagnifyingGlass,
  ChatCircle,
  ChartBar,
  ArrowRight,
  Check,
} from '@phosphor-icons/react';

export default function LandingPage() {
  const { isAuthenticated } = useAuth();

  const features = [
    {
      icon: <FilePdf size={28} className="text-[#002FA7]" />,
      title: 'PDF Upload & Indexing',
      description: 'Upload any PDF and automatically extract and index all content for instant search.'
    },
    {
      icon: <MagnifyingGlass size={28} className="text-[#002FA7]" />,
      title: 'Powerful Search',
      description: 'Find exactly what you need across all your documents with full-text search.'
    },
    {
      icon: <ChatCircle size={28} className="text-[#002FA7]" />,
      title: 'AI-Powered Q&A',
      description: 'Ask natural language questions and get accurate answers from your documents.'
    },
    {
      icon: <ChartBar size={28} className="text-[#002FA7]" />,
      title: 'Report Generation',
      description: 'Generate summaries, detailed analyses, and comparisons with AI.'
    }
  ];

  const benefits = [
    'Extract insights from PDFs in seconds',
    'No more manual document review',
    'AI understands context and relationships',
    'Secure and private document handling'
  ];

  return (
    <div className="min-h-screen bg-white">
      {/* Header */}
      <header className="sticky top-0 z-50 glass-header">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <Link to="/" className="flex items-center gap-2" data-testid="logo">
              <div className="w-10 h-10 bg-[#002FA7] rounded-sm flex items-center justify-center">
                <FilePdf size={24} weight="bold" className="text-white" />
              </div>
              <span className="font-['Chivo'] font-bold text-xl text-[#0A0A0A]">DocIndexer</span>
            </Link>
            <div className="flex items-center gap-4">
              {isAuthenticated ? (
                <Link to="/dashboard">
                  <Button className="bg-[#002FA7] hover:bg-[#001d6e] text-white rounded-sm" data-testid="dashboard-button">
                    Dashboard
                  </Button>
                </Link>
              ) : (
                <>
                  <Link to="/login">
                    <Button variant="ghost" className="text-[#0A0A0A] hover:bg-[#F3F4F6]" data-testid="login-button">
                      Sign in
                    </Button>
                  </Link>
                  <Link to="/register">
                    <Button className="bg-[#002FA7] hover:bg-[#001d6e] text-white rounded-sm" data-testid="get-started-button">
                      Get Started
                    </Button>
                  </Link>
                </>
              )}
            </div>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative overflow-hidden">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-20 lg:py-32">
          <div className="grid lg:grid-cols-2 gap-12 items-center">
            <div>
              <h1 className="font-['Chivo'] text-4xl sm:text-5xl lg:text-6xl font-bold text-[#0A0A0A] tracking-tight leading-none mb-6">
                Search, Analyze & Report from{' '}
                <span className="text-[#002FA7]">Any PDF</span>
              </h1>
              <p className="text-lg text-[#6B7280] mb-8 max-w-xl">
                Upload your PDFs, search through content instantly, ask AI-powered questions, and generate comprehensive reports. All in one place.
              </p>
              <div className="flex flex-col sm:flex-row gap-4">
                <Link to={isAuthenticated ? "/dashboard" : "/register"}>
                  <Button className="bg-[#002FA7] hover:bg-[#001d6e] text-white h-12 px-6 rounded-sm text-base" data-testid="hero-cta">
                    Start Free
                    <ArrowRight size={18} className="ml-2" />
                  </Button>
                </Link>
              </div>
              <div className="mt-8 flex flex-wrap gap-4">
                {benefits.map((benefit, index) => (
                  <div key={index} className="flex items-center gap-2 text-sm text-[#6B7280]">
                    <Check size={16} className="text-[#002FA7]" />
                    {benefit}
                  </div>
                ))}
              </div>
            </div>
            <div className="relative">
              <img
                src="https://static.prod-images.emergentagent.com/jobs/ff5a7c15-d9c3-4af3-be62-e367d2518df8/images/f2bd2336285419ffc34b4d8db8eda781eacdb07a307ddda061ad3dc622c7159f.png"
                alt="Document analysis visualization"
                className="w-full h-auto"
              />
            </div>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section className="bg-[#F8F9FA] py-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-16">
            <h2 className="font-['Chivo'] text-3xl sm:text-4xl font-bold text-[#0A0A0A] mb-4">
              Everything you need for document intelligence
            </h2>
            <p className="text-lg text-[#6B7280] max-w-2xl mx-auto">
              From simple searches to complex AI analysis, DocIndexer has you covered.
            </p>
          </div>
          <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
            {features.map((feature, index) => (
              <div key={index} className="flat-card p-6 bg-white" data-testid={`feature-${index}`}>
                <div className="w-12 h-12 bg-[#002FA7]/10 rounded-sm flex items-center justify-center mb-4">
                  {feature.icon}
                </div>
                <h3 className="font-['Chivo'] font-semibold text-lg text-[#0A0A0A] mb-2">
                  {feature.title}
                </h3>
                <p className="text-sm text-[#6B7280]">
                  {feature.description}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-20">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <h2 className="font-['Chivo'] text-3xl sm:text-4xl font-bold text-[#0A0A0A] mb-4">
            Ready to unlock insights from your documents?
          </h2>
          <p className="text-lg text-[#6B7280] mb-8">
            Join thousands of users who save hours every week with DocIndexer.
          </p>
          <Link to={isAuthenticated ? "/dashboard" : "/register"}>
            <Button className="bg-[#002FA7] hover:bg-[#001d6e] text-white h-12 px-8 rounded-sm text-base" data-testid="cta-button">
              Get Started Free
              <ArrowRight size={18} className="ml-2" />
            </Button>
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-[#E5E7EB] py-8">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col sm:flex-row items-center justify-between gap-4">
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 bg-[#002FA7] rounded-sm flex items-center justify-center">
                <FilePdf size={18} weight="bold" className="text-white" />
              </div>
              <span className="font-['Chivo'] font-semibold text-[#0A0A0A]">DocIndexer</span>
            </div>
            <p className="text-sm text-[#6B7280]">
              © 2026 DocIndexer. All rights reserved.
            </p>
          </div>
        </div>
      </footer>
    </div>
  );
}
