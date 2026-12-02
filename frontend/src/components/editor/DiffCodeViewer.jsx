import React, { useRef, useEffect, useState } from 'react';
import { DiffEditor } from '@monaco-editor/react';
import { Columns, AlignJustify } from 'lucide-react';

export const DiffCodeViewer = ({
  originalCode,
  optimizedCode,
  language = 'python',
  height = '580px',
}) => {
  const editorRef = useRef(null);
  const [isSideBySide, setIsSideBySide] = useState(() => {
    return typeof window !== 'undefined' ? window.innerWidth >= 768 : true;
  });
  const [isMobile, setIsMobile] = useState(() => {
    return typeof window !== 'undefined' ? window.innerWidth < 768 : false;
  });

  useEffect(() => {
    const handleResize = () => {
      const mobile = window.innerWidth < 768;
      setIsMobile(mobile);
      // Automatically switch to inline diff on small screens if user hasn't manually selected
    };
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  const monacoLanguageMap = {
    python: 'python',
    javascript: 'javascript',
    react: 'javascript',
    nodejs: 'javascript',
    mern: 'javascript',
    java: 'java',
    c: 'c',
    cpp: 'cpp',
  };

  const monacoLang = monacoLanguageMap[language.toLowerCase()] || 'plaintext';

  // Safely detach models before unmounting to prevent Monaco assertion error:
  // "TextModel got disposed before DiffEditorWidget model got reset"
  useEffect(() => {
    return () => {
      if (editorRef.current) {
        try {
          const model = editorRef.current.getModel();
          editorRef.current.setModel(null);
          if (model) {
            model.original?.dispose();
            model.modified?.dispose();
          }
        } catch {
          // Ignore lifecycle disposal races gracefully
        }
      }
    };
  }, []);

  const handleMount = (editor) => {
    editorRef.current = editor;
  };

  const effectiveHeight =
    isMobile && (height === '580px' || height === '600px')
      ? '440px'
      : height;

  return (
    <div className="border border-[#23283b] rounded-xl overflow-hidden shadow-2xl bg-[#1e1e1e] w-full min-w-0">
      {/* Header bar with badges & inline/side-by-side toggle */}
      <div className="bg-[#141724] border-b border-[#23283b] px-3.5 sm:px-4 py-2.5 flex flex-col sm:flex-row sm:items-center justify-between gap-2.5 text-xs font-mono text-slate-300">
        <div className="flex flex-wrap items-center gap-3 sm:gap-4">
          <div className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-rose-500/80 flex-shrink-0"></span>
            <span className="truncate">Original Code (Issues Detected)</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-500/80 flex-shrink-0"></span>
            <span className="truncate">Optimized Version</span>
          </div>
        </div>

        {/* View mode toggle (Inline / Side-by-Side) */}
        <div className="flex items-center gap-1 self-end sm:self-auto bg-[#0f111a] p-1 rounded-lg border border-[#23283b]">
          <button
            type="button"
            onClick={() => setIsSideBySide(false)}
            className={`flex items-center gap-1 px-2 py-1 rounded text-[11px] font-medium transition-colors ${
              !isSideBySide
                ? 'bg-cyan-500/20 text-cyan-400 border border-cyan-500/30'
                : 'text-slate-400 hover:text-white'
            }`}
            title="Unified inline diff (best for mobile & narrow screens)"
          >
            <AlignJustify className="w-3 h-3" />
            <span>Inline</span>
          </button>
          <button
            type="button"
            onClick={() => setIsSideBySide(true)}
            className={`flex items-center gap-1 px-2 py-1 rounded text-[11px] font-medium transition-colors ${
              isSideBySide
                ? 'bg-cyan-500/20 text-cyan-400 border border-cyan-500/30'
                : 'text-slate-400 hover:text-white'
            }`}
            title="Side-by-side diff comparison"
          >
            <Columns className="w-3 h-3" />
            <span>Split</span>
          </button>
        </div>
      </div>

      <DiffEditor
        height={effectiveHeight}
        language={monacoLang}
        original={originalCode}
        modified={optimizedCode}
        theme="vs-dark"
        keepCurrentOriginalModel={true}
        keepCurrentModifiedModel={true}
        onMount={handleMount}
        options={{
          readOnly: true,
          renderSideBySide: isSideBySide,
          minimap: { enabled: false },
          fontSize: isMobile ? 12 : 13,
          fontFamily: "'JetBrains Mono', 'Fira Code', Menlo, Monaco, monospace",
          scrollBeyondLastLine: false,
          automaticLayout: true,
          wordWrap: 'on',
          padding: { top: 10, bottom: 10 },
        }}
        loading={
          <div className="flex items-center justify-center h-full bg-[#1e1e1e] text-slate-400 font-mono text-xs p-8">
            <div className="flex items-center gap-2">
              <div className="w-3.5 h-3.5 border-2 border-cyan-400/30 border-t-cyan-400 rounded-full animate-spin"></div>
              <span>Rendering Code Diff...</span>
            </div>
          </div>
        }
      />
    </div>
  );
};
