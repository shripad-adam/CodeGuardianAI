import React, { useRef, useEffect } from 'react';
import { DiffEditor } from '@monaco-editor/react';

export const DiffCodeViewer = ({
  originalCode,
  optimizedCode,
  language = 'python',
  height = '580px',
}) => {
  const editorRef = useRef(null);

  const monacoLanguageMap = {
    python: 'python',
    javascript: 'javascript',
    java: 'java',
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

  return (
    <div className="border border-[#23283b] rounded-xl overflow-hidden shadow-2xl bg-[#1e1e1e]">
      <div className="bg-[#141724] border-b border-[#23283b] px-4 py-2.5 flex items-center justify-between text-xs font-mono text-slate-300">
        <div className="flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-rose-500/80"></span>
          <span>Original Code (Issues Detected)</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-emerald-500/80"></span>
          <span>Optimized & Refactored Version</span>
        </div>
      </div>

      <DiffEditor
        height={height}
        language={monacoLang}
        original={originalCode}
        modified={optimizedCode}
        theme="vs-dark"
        keepCurrentOriginalModel={true}
        keepCurrentModifiedModel={true}
        onMount={handleMount}
        options={{
          readOnly: true,
          renderSideBySide: true,
          minimap: { enabled: false },
          fontSize: 13,
          fontFamily: "'JetBrains Mono', 'Fira Code', Menlo, Monaco, monospace",
          scrollBeyondLastLine: false,
          automaticLayout: true,
          wordWrap: 'on',
          padding: { top: 12, bottom: 12 },
        }}
        loading={
          <div className="flex items-center justify-center h-full bg-[#1e1e1e] text-slate-400 font-mono text-xs">
            Rendering Side-by-Side Diff...
          </div>
        }
      />
    </div>
  );
};
