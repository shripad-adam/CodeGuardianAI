import React, { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { AlertCircle, GitBranch } from 'lucide-react';
import { githubApi } from '../api/githubApi';
import { getFriendlyErrorMessage } from '../utils/errorMessages';

export const GitHubCallbackPage = () => {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const [error, setError] = useState(null);

  useEffect(() => {
    const code = searchParams.get('code');
    const state = searchParams.get('state');
    const ghError = searchParams.get('error_description') || searchParams.get('error');

    if (ghError) {
      setError(`GitHub authorization declined: ${ghError}`);
      return;
    }

    if (!code || !state) {
      setError('Missing OAuth code or CSRF state parameter from GitHub redirect.');
      return;
    }

    const exchange = async () => {
      try {
        await githubApi.completeCallback(code, state);
        navigate('/github', { replace: true });
      } catch (err) {
        setError(getFriendlyErrorMessage(err, 'Unable to complete GitHub OAuth sign-in. Please try connecting again.'));
      }
    };

    exchange();
  }, [searchParams, navigate]);

  return (
    <div className="min-h-[60vh] flex items-center justify-center p-4">
      <div className="max-w-md w-full bg-[#141724] border border-[#23283b] rounded-2xl p-6 text-center space-y-4">
        {error ? (
          <>
            <AlertCircle className="w-10 h-10 text-rose-400 mx-auto" />
            <h2 className="text-lg font-bold text-white">GitHub Connection Failed</h2>
            <p className="text-xs text-rose-300 break-words">{error}</p>
            <button
              type="button"
              onClick={() => navigate('/github')}
              className="px-4 py-2 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold text-xs transition-colors"
            >
              Back to GitHub Workspace
            </button>
          </>
        ) : (
          <>
            <div className="w-12 h-12 rounded-2xl bg-cyan-500/10 border border-cyan-500/20 flex items-center justify-center mx-auto">
              <GitBranch className="w-6 h-6 text-cyan-400 animate-pulse" />
            </div>
            <h2 className="text-base font-bold text-white">Connecting GitHub Account...</h2>
            <p className="text-xs text-slate-400">
              Securing your encrypted token and syncing repositories.
            </p>
          </>
        )}
      </div>
    </div>
  );
};
