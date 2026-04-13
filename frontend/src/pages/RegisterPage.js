import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { FilePdf, Eye, EyeSlash, ArrowRight } from '@phosphor-icons/react';

export default function RegisterPage() {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { register } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (password.length < 6) {
      setError('Password must be at least 6 characters');
      return;
    }

    setLoading(true);

    const result = await register(email, password, name);
    
    if (result.success) {
      navigate('/dashboard');
    } else {
      setError(result.error);
    }
    
    setLoading(false);
  };

  return (
    <div className="min-h-screen bg-white flex">
      {/* Left Panel - Form */}
      <div className="w-full lg:w-1/2 flex items-center justify-center p-8">
        <div className="w-full max-w-md">
          {/* Logo */}
          <Link to="/" className="flex items-center gap-2 mb-12" data-testid="logo-link">
            <div className="w-10 h-10 bg-[#002FA7] rounded-sm flex items-center justify-center">
              <FilePdf size={24} weight="bold" className="text-white" />
            </div>
            <span className="font-['Chivo'] font-bold text-xl text-[#0A0A0A]">DocIndexer</span>
          </Link>

          <h1 className="font-['Chivo'] text-3xl font-bold text-[#0A0A0A] mb-2">Create your account</h1>
          <p className="text-[#6B7280] mb-8">Start analyzing your documents with AI</p>

          {error && (
            <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-sm mb-6" data-testid="register-error">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-6">
            <div>
              <Label htmlFor="name" className="text-sm font-medium text-[#0A0A0A]">Full Name</Label>
              <Input
                id="name"
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="John Doe"
                className="mt-1.5 h-11 border-[#E5E7EB] focus:border-[#002FA7] focus:ring-[#002FA7]"
                required
                data-testid="register-name-input"
              />
            </div>

            <div>
              <Label htmlFor="email" className="text-sm font-medium text-[#0A0A0A]">Email</Label>
              <Input
                id="email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="mt-1.5 h-11 border-[#E5E7EB] focus:border-[#002FA7] focus:ring-[#002FA7]"
                required
                data-testid="register-email-input"
              />
            </div>

            <div>
              <Label htmlFor="password" className="text-sm font-medium text-[#0A0A0A]">Password</Label>
              <div className="relative mt-1.5">
                <Input
                  id="password"
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="At least 6 characters"
                  className="h-11 border-[#E5E7EB] focus:border-[#002FA7] focus:ring-[#002FA7] pr-10"
                  required
                  data-testid="register-password-input"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-[#6B7280] hover:text-[#0A0A0A]"
                  data-testid="toggle-password-visibility"
                >
                  {showPassword ? <EyeSlash size={20} /> : <Eye size={20} />}
                </button>
              </div>
            </div>

            <Button
              type="submit"
              disabled={loading}
              className="w-full h-11 bg-[#002FA7] hover:bg-[#001d6e] text-white font-medium rounded-sm transition-colors"
              data-testid="register-submit-button"
            >
              {loading ? 'Creating account...' : 'Create account'}
              {!loading && <ArrowRight size={18} className="ml-2" />}
            </Button>
          </form>

          <p className="mt-8 text-center text-sm text-[#6B7280]">
            Already have an account?{' '}
            <Link to="/login" className="text-[#002FA7] font-medium hover:underline" data-testid="login-link">
              Sign in
            </Link>
          </p>
        </div>
      </div>

      {/* Right Panel - Image */}
      <div className="hidden lg:block lg:w-1/2 relative bg-[#F8F9FA]">
        <div className="absolute inset-0 flex items-center justify-center p-12">
          <img
            src="https://static.prod-images.emergentagent.com/jobs/ff5a7c15-d9c3-4af3-be62-e367d2518df8/images/f2bd2336285419ffc34b4d8db8eda781eacdb07a307ddda061ad3dc622c7159f.png"
            alt="Document analysis"
            className="max-w-full max-h-full object-contain"
          />
        </div>
        <div className="absolute bottom-12 left-12 right-12">
          <h2 className="font-['Chivo'] text-2xl font-bold text-[#0A0A0A] mb-2">
            Your documents, smarter
          </h2>
          <p className="text-[#6B7280]">
            Upload PDFs, ask questions, and get AI-powered insights in seconds.
          </p>
        </div>
      </div>
    </div>
  );
}
