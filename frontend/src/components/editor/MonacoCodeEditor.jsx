import React from 'react';
import Editor from '@monaco-editor/react';

export const MonacoCodeEditor = ({
  code,
  onChange,
  language = 'python',
  height = '560px',
  readOnly = false,
}) => {
  // Map our language keys to Monaco language IDs
  const monacoLanguageMap = {
    python: 'python',
    javascript: 'javascript',
    java: 'java',
    cpp: 'cpp',
  };

  const monacoLang = monacoLanguageMap[language.toLowerCase()] || 'plaintext';

  return (
    <div className="border border-[#23283b] rounded-b-xl overflow-hidden shadow-2xl bg-[#1e1e1e]">
      <Editor
        height={height}
        language={monacoLang}
        value={code}
        onChange={(val) => onChange && onChange(val || '')}
        theme="vs-dark"
        options={{
          readOnly,
          minimap: { enabled: true },
          fontSize: 13.5,
          fontFamily: "'JetBrains Mono', 'Fira Code', Menlo, Monaco, 'Courier New', monospace",
          lineNumbers: 'on',
          roundedSelection: true,
          scrollBeyondLastLine: false,
          automaticLayout: true,
          tabSize: 4,
          wordWrap: 'on',
          padding: { top: 12, bottom: 12 },
          cursorBlinking: 'smooth',
          smoothScrolling: true,
        }}
        loading={
          <div className="flex items-center justify-center h-full bg-[#1e1e1e] text-slate-400 font-mono text-xs">
            Loading Monaco Editor...
          </div>
        }
      />
    </div>
  );
};
