import React, { useRef } from 'react';
import { Upload, Trash2, BookOpen, Sparkles, ChevronDown } from 'lucide-react';
import { STARTER_CODE } from '../../utils/starterCode';

export const EditorToolbar = ({
  language,
  setLanguage,
  code,
  setCode,
  onSubmit,
  isAnalyzing,
}) => {
  const fileInputRef = useRef(null);

  const handleLanguageChange = (newLang) => {
    setLanguage(newLang);
    // If editor is currently empty or contains an unmodified template, swap template
    if (!code.trim() || Object.values(STARTER_CODE).includes(code)) {
      setCode(STARTER_CODE[newLang] || '');
    }
  };

  const handleLoadExample = () => {
    if (STARTER_CODE[language]) {
      setCode(STARTER_CODE[language]);
    }
  };

  const handleFileUpload = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    // Detect language from extension
    const name = file.name.toLowerCase();
    if (name.endsWith('.py')) setLanguage('python');
    else if (name.endsWith('.js') || name.endsWith('.jsx') || name.endsWith('.ts')) setLanguage('javascript');
    else if (name.endsWith('.java')) setLanguage('java');
    else if (name.endsWith('.cpp') || name.endsWith('.c') || name.endsWith('.h') || name.endsWith('.hpp')) setLanguage('cpp');

    const reader = new FileReader();
    reader.onload = (event) => {
      const content = event.target?.result;
      if (typeof content === 'string') {
        setCode(content);
      }
    };
    reader.readAsText(file);
    // Reset file input value
    e.target.value = '';
  };

  const lineCount = code ? code.split('\n').length : 0;
  const charCount = code ? code.length : 0;

  return (
    <div className="bg-[#141724] border border-[#23283b] rounded-t-xl p-3 flex flex-wrap items-center justify-between gap-3 border-b-0">
      <div className="flex items-center gap-3">
        {/* Language selector */}
        <div className="relative">
          <select
            value={language}
            onChange={(e) => handleLanguageChange(e.target.value)}
            disabled={isAnalyzing}
            className="appearance-none bg-[#0f111a] border border-[#293046] text-slate-200 text-xs font-mono py-1.5 pl-3 pr-8 rounded-lg focus:outline-none focus:border-cyan-500 cursor-pointer disabled:opacity-50"
          >
            <option value="python">Python (.py)</option>
            <option value="javascript">JavaScript (.js)</option>
            <option value="java">Java (.java)</option>
            <option value="cpp">C / C++ (.cpp)</option>
          </select>
          <ChevronDown className="w-3.5 h-3.5 text-slate-400 absolute right-2.5 top-1/2 -translate-y-1/2 pointer-events-none" />
        </div>

        {/* Load Example Template */}
        <button
          type="button"
          onClick={handleLoadExample}
          disabled={isAnalyzing}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#1a1f30] hover:bg-[#232a42] text-slate-300 text-xs font-medium transition-colors border border-[#262e45]"
          title="Load benchmark sample code with common issues"
        >
          <BookOpen className="w-3.5 h-3.5 text-cyan-400" />
          <span>Load Example</span>
        </button>

        {/* Upload Source File */}
        <button
          type="button"
          onClick={() => fileInputRef.current?.click()}
          disabled={isAnalyzing}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#1a1f30] hover:bg-[#232a42] text-slate-300 text-xs font-medium transition-colors border border-[#262e45]"
          title="Upload source file from disk"
        >
          <Upload className="w-3.5 h-3.5 text-blue-400" />
          <span>Upload File</span>
        </button>
        <input
          type="file"
          ref={fileInputRef}
          onChange={handleFileUpload}
          accept=".py,.js,.jsx,.ts,.tsx,.java,.cpp,.c,.h,.hpp,.txt"
          className="hidden"
        />

        {/* Clear Code */}
        <button
          type="button"
          onClick={() => setCode('')}
          disabled={isAnalyzing || !code}
          className="flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 text-xs transition-colors disabled:opacity-40"
          title="Clear editor"
        >
          <Trash2 className="w-3.5 h-3.5" />
          <span>Clear</span>
        </button>
      </div>

      {/* Right controls: stats & submit */}
      <div className="flex items-center gap-4">
        <div className="hidden sm:flex items-center gap-3 text-xs font-mono text-slate-400">
          <span>{lineCount} lines</span>
          <span className="text-slate-600">&bull;</span>
          <span>{charCount} chars</span>
        </div>

        <button
          type="button"
          onClick={onSubmit}
          disabled={isAnalyzing || !code.trim()}
          className="flex items-center gap-2 py-1.5 px-4 rounded-lg bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-white font-medium text-xs shadow-md shadow-cyan-500/20 transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {isAnalyzing ? (
            <>
              <div className="w-3.5 h-3.5 border-2 border-white/20 border-t-white rounded-full animate-spin"></div>
              <span>Auditing...</span>
            </>
          ) : (
            <>
              <Sparkles className="w-3.5 h-3.5" />
              <span>Review Code</span>
            </>
          )}
        </button>
      </div>
    </div>
  );
};
