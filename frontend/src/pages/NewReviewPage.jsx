import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Sparkles, Terminal, AlertCircle } from 'lucide-react';
import { reviewApi } from '../api/reviewApi';
import { useAuth } from '../context/AuthContext';
import { EditorToolbar } from '../components/editor/EditorToolbar';
import { MonacoCodeEditor } from '../components/editor/MonacoCodeEditor';
import { STARTER_CODE } from '../utils/starterCode';

export const NewReviewPage = () => {
  const { user } = useAuth();

  const getInitialLanguage = () => {
    return user?.settings?.default_language || localStorage.getItem('codeguardian_default_lang') || 'python';
  };

  const initialLang = getInitialLanguage();

  const [title, setTitle] = useState('Untitled');
  const [language, setLanguage] = useState(initialLang);
  const [code, setCode] = useState(STARTER_CODE[initialLang] || STARTER_CODE.python);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisStep, setAnalysisStep] = useState(1);
  const [error, setError] = useState(null);

  const navigate = useNavigate();

  // Sync with user's preferred default language when profile is loaded/updated
  useEffect(() => {
    const userDefault = user?.settings?.default_language || localStorage.getItem('codeguardian_default_lang');
    if (userDefault && userDefault !== language) {
      const isUnmodifiedStarter = !code.trim() || Object.values(STARTER_CODE).includes(code);
      setLanguage(userDefault);
      if (isUnmodifiedStarter) {
        setCode(STARTER_CODE[userDefault] || '');
      }
    }
  }, [user]);

  // Fetch next sequential incremental title (e.g. Untitled, Untitled1, Untitled2...)
  useEffect(() => {
    const fetchNextTitle = async () => {
      try {
        const res = await reviewApi.getNextTitle();
        if (res?.title) {
          setTitle(res.title);
        }
      } catch (err) {
        // Keep fallback default
      }
    };
    fetchNextTitle();
  }, []);

  const handleSubmit = async () => {
    if (!code.trim()) {
      setError('Source code cannot be empty.');
      return;
    }

    setError(null);
    setIsAnalyzing(true);
    setAnalysisStep(1);

    // Simulate multi-stage visual progression while request processes
    const stepTimer1 = setTimeout(() => setAnalysisStep(2), 700);
    const stepTimer2 = setTimeout(() => setAnalysisStep(3), 1600);

    try {
      const result = await reviewApi.submitReview({
        title: title.trim() || 'Untitled',
        language,
        code,
      });

      clearTimeout(stepTimer1);
      clearTimeout(stepTimer2);
      navigate(`/reviews/${result.id}`);
    } catch (err) {
      clearTimeout(stepTimer1);
      clearTimeout(stepTimer2);
      const msg = err.response?.data?.detail || 'Code review submission failed. Please try again.';
      setError(msg);
      setIsAnalyzing(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Page Title & Audit Name */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 pb-4 border-b border-[#202538]">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight flex items-center gap-2">
            <span>New Code Review</span>
            <span className="text-xs font-mono px-2 py-0.5 rounded bg-cyan-500/10 text-cyan-400 border border-cyan-500/20">
              Live Engine
            </span>
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Submit source code for automated deterministic static linting and Google Gemini AI reasoning
          </p>
        </div>

        <div className="w-full sm:w-72">
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            disabled={isAnalyzing}
            placeholder="Untitled"
            className="w-full px-3.5 py-2 bg-[#141724] border border-[#252b3f] rounded-lg text-white text-xs font-medium placeholder-slate-500 focus:outline-none focus:border-cyan-500"
          />
        </div>
      </div>

      {/* Error Alert */}
      {error && (
        <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 flex items-start gap-3 text-rose-400 text-sm">
          <AlertCircle className="w-5 h-5 flex-shrink-0 mt-0.5" />
          <span>{error}</span>
        </div>
      )}

      {/* Editor & Toolbar Container */}
      <div className="relative">
        <EditorToolbar
          language={language}
          setLanguage={setLanguage}
          code={code}
          setCode={setCode}
          onSubmit={handleSubmit}
          isAnalyzing={isAnalyzing}
        />
        <MonacoCodeEditor
          code={code}
          onChange={setCode}
          language={language}
          height="580px"
          readOnly={isAnalyzing}
        />

        {/* Multi-stage Analysis Overlay */}
        {isAnalyzing && (
          <div className="absolute inset-0 bg-[#0f111a]/85 backdrop-blur-sm rounded-xl flex items-center justify-center z-10 p-6">
            <div className="max-w-md w-full bg-[#141724] border border-[#293046] rounded-2xl p-6 shadow-2xl text-center space-y-5">
              <div className="w-12 h-12 rounded-2xl bg-gradient-to-tr from-cyan-500 to-violet-600 flex items-center justify-center mx-auto shadow-lg shadow-cyan-500/25 animate-pulse">
                <Sparkles className="w-6 h-6 text-white" />
              </div>

              <div>
                <h3 className="text-lg font-bold text-white tracking-tight">Analyzing Code Intelligence</h3>
                <p className="text-xs text-slate-400 mt-1">Executing hybrid static and generative review pipeline</p>
              </div>

              {/* Progress Steps */}
              <div className="space-y-2.5 text-left text-xs font-mono">
                <div className={`p-2.5 rounded-lg flex items-center gap-3 transition-colors ${
                  analysisStep >= 1 ? 'bg-cyan-500/10 text-cyan-300 border border-cyan-500/30' : 'bg-[#0f111a] text-slate-500'
                }`}>
                  <div className={`w-2 h-2 rounded-full ${analysisStep >= 1 ? 'bg-cyan-400 animate-ping' : 'bg-slate-600'}`}></div>
                  <span>1. Executing deterministic static AST rules ({language})...</span>
                </div>

                <div className={`p-2.5 rounded-lg flex items-center gap-3 transition-colors ${
                  analysisStep >= 2 ? 'bg-purple-500/10 text-purple-300 border border-purple-500/30' : 'bg-[#0f111a] text-slate-500'
                }`}>
                  <div className={`w-2 h-2 rounded-full ${analysisStep >= 2 ? 'bg-purple-400 animate-ping' : 'bg-slate-600'}`}></div>
                  <span>2. Synthesizing semantic reasoning via Google Gemini...</span>
                </div>

                <div className={`p-2.5 rounded-lg flex items-center gap-3 transition-colors ${
                  analysisStep >= 3 ? 'bg-emerald-500/10 text-emerald-300 border border-emerald-500/30' : 'bg-[#0f111a] text-slate-500'
                }`}>
                  <div className={`w-2 h-2 rounded-full ${analysisStep >= 3 ? 'bg-emerald-400 animate-ping' : 'bg-slate-600'}`}></div>
                  <span>3. Calculating explainable 0–100 quality scorecard...</span>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
