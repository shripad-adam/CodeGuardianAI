import React, { useState, useEffect } from 'react';
import Editor from '@monaco-editor/react';

export const MonacoCodeEditor = ({
  code,
  onChange,
  language = 'python',
  height = '560px',
  readOnly = false,
}) => {
  const [isMobile, setIsMobile] = useState(false);

  useEffect(() => {
    const checkWidth = () => {
      setIsMobile(window.innerWidth < 768);
    };
    checkWidth();
    window.addEventListener('resize', checkWidth);
    return () => window.removeEventListener('resize', checkWidth);
  }, []);

  // Map our project types / language keys to Monaco language IDs
  const monacoLanguageMap = {
    python: 'python',
    javascript: 'javascript',
    react: 'javascript',
    nodejs: 'javascript',
    mern: 'javascript',
    java: 'java',
    c: 'c',
    cpp: 'cpp',
    auto: 'javascript',
  };

  const monacoLang = monacoLanguageMap[language.toLowerCase()] || 'plaintext';

  // Determine responsive height if default 560px/580px was passed
  const effectiveHeight =
    isMobile && (height === '560px' || height === '580px' || height === '600px')
      ? '420px'
      : height;

  return (
    <div className="border border-[#23283b] rounded-b-xl overflow-hidden shadow-2xl bg-[#1e1e1e] w-full min-w-0">
      <Editor
        height={effectiveHeight}
        language={monacoLang}
        value={code}
        onChange={(val) => onChange && onChange(val || '')}
        theme="vs-dark"
        options={{
          readOnly,
          minimap: { enabled: !isMobile },
          fontSize: isMobile ? 12 : 13.5,
          fontFamily: "'JetBrains Mono', 'Fira Code', Menlo, Monaco, 'Courier New', monospace",
          lineNumbers: 'on',
          lineNumbersMinChars: isMobile ? 2 : 3,
          roundedSelection: true,
          scrollBeyondLastLine: false,
          automaticLayout: true,
          tabSize: 4,
          wordWrap: 'on',
          wrappingIndent: 'indent',
          padding: { top: 10, bottom: 10 },
          cursorBlinking: 'smooth',
          smoothScrolling: true,
        }}
        loading={
          <div className="flex items-center justify-center h-full bg-[#1e1e1e] text-slate-400 font-mono text-xs p-8">
            <div className="flex items-center gap-2">
              <div className="w-3.5 h-3.5 border-2 border-cyan-400/30 border-t-cyan-400 rounded-full animate-spin"></div>
              <span>Loading Monaco Editor...</span>
            </div>
          </div>
        }
      />
    </div>
  );
};
