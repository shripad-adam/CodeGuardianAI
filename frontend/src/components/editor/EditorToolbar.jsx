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
  onFileNameDetected,
}) => {
  const fileInputRef = useRef(null);

  const handleLanguageChange = (newLang) => {
    setLanguage(newLang);
    // If editor is currently empty or contains an unmodified template, swap template
    if (newLang !== 'auto' && (!code.trim() || Object.values(STARTER_CODE).includes(code))) {
      setCode(STARTER_CODE[newLang] || '');
    }
  };

  const handleLoadExample = () => {
    const target = language === 'auto' ? 'mern' : language;
    if (STARTER_CODE[target]) {
      setCode(STARTER_CODE[target]);
    }
  };

  const handleFileUpload = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (onFileNameDetected) {
      onFileNameDetected(file.name);
    }

    const name = file.name.toLowerCase();
    if (name.endsWith('.py')) setLanguage('python');
    else if (name.endsWith('.jsx') || name.endsWith('.tsx')) setLanguage('react');
    else if (name.endsWith('.js') || name.endsWith('.ts') || name.endsWith('.mjs')) setLanguage('auto');
    else if (name.endsWith('.java')) setLanguage('java');
    else if (name.endsWith('.c')) setLanguage('c');
    else if (name.endsWith('.cpp') || name.endsWith('.cc') || name.endsWith('.hpp') || name.endsWith('.h')) setLanguage('cpp');

    const reader = new FileReader();
    reader.onload = (event) => {
      const content = event.target?.result;
      if (typeof content === 'string') {
        setCode(content);
      }
    };
    reader.readAsText(file);
    e.target.value = '';
  };

  const lineCount = code ? code.split('\n').length : 0;
  const charCount = code ? code.length : 0;

  return (
    <div className="bg-[#141724] border border-[#23283b] rounded-t-xl p-2.5 sm:p-3 flex flex-col md:flex-row items-stretch md:items-center justify-between gap-2.5 sm:gap-3 border-b-0 w-full min-w-0">
      {/* Left toolbar items: language/project selector, example, upload, clear */}
      <div className="flex flex-wrap items-center gap-1.5 sm:gap-2">
        <div className="relative min-w-[165px] sm:min-w-[185px]">
          <select
            value={language}
            onChange={(e) => handleLanguageChange(e.target.value)}
            disabled={isAnalyzing}
            className="w-full appearance-none bg-[#0f111a] border border-[#293046] text-slate-200 text-xs font-mono py-2 pl-2.5 pr-7 rounded-lg focus:outline-none focus:border-cyan-500 cursor-pointer disabled:opacity-50 min-h-[38px]"
            aria-label="Project type or programming language"
          >
            <option value="auto">Auto-Detect Stack</option>
            <option value="python">Python (.py)</option>
            <option value="java">Java (.java)</option>
            <option value="javascript">JavaScript (.js)</option>
            <option value="react">React.js (.jsx/.tsx)</option>
            <option value="nodejs">Node.js / Express</option>
            <option value="c">C (.c)</option>
            <option value="cpp">C++ (.cpp)</option>
            <option value="mern">MERN Stack</option>
          </select>
          <ChevronDown className="w-3.5 h-3.5 text-slate-400 absolute right-2 top-1/2 -translate-y-1/2 pointer-events-none" />
        </div>

        <button
          type="button"
          onClick={handleLoadExample}
          disabled={isAnalyzing}
          className="flex items-center gap-1.5 px-2.5 sm:px-3 py-2 rounded-lg bg-[#1a1f30] hover:bg-[#232a42] text-slate-300 text-xs font-medium transition-colors border border-[#262e45] min-h-[38px]"
          title="Load sample code with realistic defects"
        >
          <BookOpen className="w-3.5 h-3.5 text-cyan-400 flex-shrink-0" />
          <span className="hidden xs:inline">Example</span>
        </button>

        <button
          type="button"
          onClick={() => fileInputRef.current?.click()}
          disabled={isAnalyzing}
          className="flex items-center gap-1.5 px-2.5 sm:px-3 py-2 rounded-lg bg-[#1a1f30] hover:bg-[#232a42] text-slate-300 text-xs font-medium transition-colors border border-[#262e45] min-h-[38px]"
          title="Upload source file from disk"
        >
          <Upload className="w-3.5 h-3.5 text-blue-400 flex-shrink-0" />
          <span className="hidden xs:inline">Upload</span>
        </button>
        <input
          type="file"
          ref={fileInputRef}
          onChange={handleFileUpload}
          accept=".py,.js,.jsx,.ts,.tsx,.mjs,.java,.cpp,.cc,.c,.h,.hpp,.txt"
          className="hidden"
        />

        <button
          type="button"
          onClick={() => setCode('')}
          disabled={isAnalyzing || !code}
          className="flex items-center gap-1 px-2.5 py-2 rounded-lg text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 text-xs transition-colors disabled:opacity-40 min-h-[38px]"
          title="Clear editor"
        >
          <Trash2 className="w-3.5 h-3.5 flex-shrink-0" />
          <span className="hidden xs:inline">Clear</span>
        </button>
      </div>

      {/* Right controls: stats & submit */}
      <div className="flex items-center justify-between md:justify-end gap-3 pt-1 md:pt-0 border-t md:border-t-0 border-[#202538]">
        <div className="flex items-center gap-2 text-[11px] sm:text-xs font-mono text-slate-400">
          <span>{lineCount} lines</span>
          <span className="text-slate-600">&bull;</span>
          <span>{charCount} chars</span>
        </div>

        <button
          type="button"
          onClick={onSubmit}
          disabled={isAnalyzing || !code.trim()}
          className="flex items-center justify-center gap-2 py-2 px-4 rounded-lg bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-white font-medium text-xs shadow-md shadow-cyan-500/20 transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed min-h-[38px]"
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
