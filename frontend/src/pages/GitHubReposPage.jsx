import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Github,
  GitBranch,
  Search,
  Lock,
  Globe,
  Sparkles,
  FolderTree,
  FileCode,
  CheckCircle2,
  AlertCircle,
  Unplug,
  KeyRound,
  GitCompare,
  RefreshCw,
  History,
} from 'lucide-react';
import { githubApi } from '../api/githubApi';
import { Badge } from '../components/common/Badge';
import { getFriendlyErrorMessage } from '../utils/errorMessages';

export const GitHubReposPage = () => {
  const navigate = useNavigate();

  const [status, setStatus] = useState(null);
  const [loadingStatus, setLoadingStatus] = useState(true);
  const [patInput, setPatInput] = useState('');
  const [connecting, setConnecting] = useState(false);
  const [error, setError] = useState('');

  const [repos, setRepos] = useState([]);
  const [loadingRepos, setLoadingRepos] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');

  const [selectedRepo, setSelectedRepo] = useState(null);
  const [branches, setBranches] = useState([]);
  const [selectedBranch, setSelectedBranch] = useState('');
  const [repoDetails, setRepoDetails] = useState(null);
  const [loadingDetails, setLoadingDetails] = useState(false);

  const [analyzing, setAnalyzing] = useState(false);
  const [recentAnalysesCount, setRecentAnalysesCount] = useState(0);

  const loadInitialData = async () => {
    setLoadingStatus(true);
    setError('');
    try {
      const st = await githubApi.getStatus();
      setStatus(st);
      if (st.connected) {
        await Promise.all([fetchRepos(), fetchRecentAnalyses()]);
      } else {
        await fetchRecentAnalyses();
      }
    } catch (err) {
      setError(getFriendlyErrorMessage(err, 'Unable to verify your GitHub connection status. Please try again.'));
    } finally {
      setLoadingStatus(false);
    }
  };

  useEffect(() => {
    loadInitialData();
  }, []);

  const fetchRepos = async (q = '') => {
    setLoadingRepos(true);
    try {
      const list = await githubApi.listRepos(q ? { search: q } : {});
      setRepos(list);
    } catch (err) {
      setError(getFriendlyErrorMessage(err, 'Unable to load your GitHub repositories. Please verify your connection and try again.'));
    } finally {
      setLoadingRepos(false);
    }
  };

  const fetchRecentAnalyses = async () => {
    try {
      const data = await githubApi.listAnalyses({ page: 1, page_size: 1 });
      setRecentAnalysesCount(data.total || 0);
    } catch {
      // Ignore if empty
    }
  };

  const handleOAuthConnect = async () => {
    setError('');
    try {
      const res = await githubApi.getAuthUrl();
      window.location.href = res.authorize_url;
    } catch (err) {
      setError(getFriendlyErrorMessage(err, 'Unable to initiate GitHub OAuth sign-in. Please verify server OAuth settings or connect with a Personal Access Token.'));
    }
  };

  const handlePatConnect = async (e) => {
    e.preventDefault();
    if (!patInput.trim()) return;
    setConnecting(true);
    setError('');
    try {
      const res = await githubApi.connectWithPat(patInput.trim());
      setStatus(res);
      setPatInput('');
      await fetchRepos();
    } catch (err) {
      setError(getFriendlyErrorMessage(err, 'The provided GitHub Personal Access Token could not be verified. Please ensure it is active and includes repository read permissions.'));
    } finally {
      setConnecting(false);
    }
  };

  const handleDisconnect = async () => {
    if (!window.confirm('Disconnect your GitHub account?')) return;
    try {
      await githubApi.disconnect();
      setStatus({ connected: false, oauth_configured: status?.oauth_configured });
      setRepos([]);
      setSelectedRepo(null);
      setRepoDetails(null);
    } catch (err) {
      setError(getFriendlyErrorMessage(err, 'Unable to disconnect your GitHub account right now. Please try again.'));
    }
  };

  const handleSelectRepo = async (repo) => {
    setSelectedRepo(repo);
    setSelectedBranch(repo.default_branch);
    setRepoDetails(null);
    setBranches([]);
    setLoadingDetails(true);
    setError('');

    try {
      const [branchList, details] = await Promise.all([
        githubApi.listBranches(repo.owner, repo.name),
        githubApi.getRepoDetails(repo.owner, repo.name, repo.default_branch),
      ]);
      setBranches(branchList);
      setRepoDetails(details);
    } catch (err) {
      setError(getFriendlyErrorMessage(err, 'Unable to inspect this repository. Please verify repository permissions and try again.'));
    } finally {
      setLoadingDetails(false);
    }
  };

  const handleBranchChange = async (branchName) => {
    if (!selectedRepo) return;
    setSelectedBranch(branchName);
    setLoadingDetails(true);
    setError('');
    try {
      const details = await githubApi.getRepoDetails(selectedRepo.owner, selectedRepo.name, branchName);
      setRepoDetails(details);
    } catch (err) {
      setError(getFriendlyErrorMessage(err, 'Unable to load the selected branch structure. Please try again.'));
    } finally {
      setLoadingDetails(false);
    }
  };

  const handleAnalyzeRepo = async () => {
    if (!selectedRepo) return;
    setAnalyzing(true);
    setError('');
    try {
      const result = await githubApi.analyzeRepository({
        owner: selectedRepo.owner,
        repo: selectedRepo.name,
        branch: selectedBranch || selectedRepo.default_branch,
      });
      navigate(`/github/analyses/${result.id}`);
    } catch (err) {
      setError(getFriendlyErrorMessage(err, 'Repository analysis could not be completed. Please confirm repository access and retry.'));
      setAnalyzing(false);
    }
  };

  const filteredRepos = repos.filter((r) =>
    r.full_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    (r.description || '').toLowerCase().includes(searchQuery.toLowerCase())
  );

  if (loadingStatus) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="flex flex-col items-center gap-3">
          <div className="w-10 h-10 border-4 border-cyan-500/20 border-t-cyan-400 rounded-full animate-spin"></div>
          <span className="text-sm font-medium text-slate-400">Loading GitHub Workspace...</span>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6 w-full min-w-0">
      {/* Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 pb-4 border-b border-[#202538]">
        <div>
          <h1 className="text-xl sm:text-2xl font-bold text-white tracking-tight flex items-center gap-2.5 flex-wrap">
            <Github className="w-6 h-6 text-cyan-400 flex-shrink-0" />
            <span>GitHub Repository Analyzer</span>
          </h1>
          <p className="text-xs sm:text-sm text-slate-400 mt-1">
            Connect GitHub, inspect project architecture, scan multi-file repos, and compare commit audits
          </p>
        </div>

        <div className="flex items-center gap-2.5 w-full sm:w-auto flex-wrap">
          <Link
            to="/history?tab=github"
            className="flex-1 sm:flex-initial flex items-center justify-center gap-2 py-2 px-3.5 rounded-lg bg-[#141724] hover:bg-[#1e2336] border border-[#2a3149] text-slate-200 text-xs font-medium transition-colors min-h-[38px]"
          >
            <History className="w-3.5 h-3.5 text-cyan-400" />
            <span>Scan History{recentAnalysesCount > 0 ? ` (${recentAnalysesCount})` : ''}</span>
          </Link>
          {recentAnalysesCount >= 2 && (
            <Link
              to="/github/compare"
              className="flex-1 sm:flex-initial flex items-center justify-center gap-2 py-2 px-3.5 rounded-lg bg-[#141724] hover:bg-[#1e2336] border border-purple-500/30 text-purple-300 text-xs font-medium transition-colors min-h-[38px]"
            >
              <GitCompare className="w-3.5 h-3.5" />
              <span>Compare Commits</span>
            </Link>
          )}
          {status?.connected && (
            <button
              type="button"
              onClick={handleDisconnect}
              className="flex items-center justify-center gap-1.5 py-2 px-3 rounded-lg bg-rose-500/10 hover:bg-rose-500/20 border border-rose-500/30 text-rose-400 text-xs font-medium transition-colors min-h-[38px]"
            >
              <Unplug className="w-3.5 h-3.5" />
              <span>Disconnect @{status.github_username}</span>
            </button>
          )}
        </div>
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 flex items-start gap-2.5 text-rose-400 text-xs sm:text-sm">
          <AlertCircle className="w-4 h-4 sm:w-5 sm:h-5 flex-shrink-0 mt-0.5" />
          <span className="break-words">{error}</span>
        </div>
      )}

      {/* Not Connected Card */}
      {!status?.connected ? (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="bg-[#141724] border border-[#23283b] rounded-2xl p-5 sm:p-6 space-y-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-cyan-500/10 border border-cyan-500/20 flex items-center justify-center text-cyan-400">
                <Github className="w-5 h-5" />
              </div>
              <div>
                <h3 className="font-semibold text-white text-base">GitHub OAuth Authentication</h3>
                <p className="text-xs text-slate-400">Authorize read-only access to public & private repositories</p>
              </div>
            </div>
            <p className="text-xs text-slate-400 leading-relaxed">
              Tokens are encrypted at rest with Fernet AES encryption on the backend and are never exposed to the browser or used to execute untrusted code.
            </p>
            <button
              type="button"
              onClick={handleOAuthConnect}
              className="w-full py-2.5 px-4 rounded-lg bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-white font-medium text-xs sm:text-sm shadow-lg shadow-cyan-500/20 transition-all flex items-center justify-center gap-2 min-h-[42px]"
            >
              <Github className="w-4 h-4" />
              <span>Connect with GitHub OAuth</span>
            </button>
            {!status?.oauth_configured && (
              <p className="text-[11px] text-amber-400/90">
                Tip: To enable OAuth redirect, set <code>GITHUB_CLIENT_ID</code> and <code>GITHUB_CLIENT_SECRET</code> in <code>backend/.env</code>, or use a Personal Access Token on the right.
              </p>
            )}
          </div>

          <div className="bg-[#141724] border border-[#23283b] rounded-2xl p-5 sm:p-6 space-y-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-purple-500/10 border border-purple-500/20 flex items-center justify-center text-purple-400">
                <KeyRound className="w-5 h-5" />
              </div>
              <div>
                <h3 className="font-semibold text-white text-base">Connect with Personal Access Token</h3>
                <p className="text-xs text-slate-400">Instant read-only authentication using a fine-grained or classic PAT</p>
              </div>
            </div>

            <form onSubmit={handlePatConnect} className="space-y-3">
              <input
                type="password"
                value={patInput}
                onChange={(e) => setPatInput(e.target.value)}
                placeholder="ghp_xxxxxxxxxxxxxxxxxxxx or github_pat_..."
                className="w-full px-3.5 py-2.5 bg-[#0f111a] border border-[#252b3f] rounded-lg text-white text-xs font-mono placeholder-slate-500 focus:outline-none focus:border-cyan-500 min-h-[42px]"
                required
              />
              <button
                type="submit"
                disabled={connecting}
                className="w-full py-2.5 px-4 rounded-lg bg-[#1c2235] hover:bg-[#252c44] border border-purple-500/30 text-purple-300 font-medium text-xs sm:text-sm transition-colors flex items-center justify-center gap-2 disabled:opacity-50 min-h-[42px]"
              >
                <KeyRound className="w-4 h-4" />
                <span>{connecting ? 'Verifying Token...' : 'Verify & Connect Token'}</span>
              </button>
            </form>
          </div>
        </div>
      ) : (
        /* Connected Workspace: Repo Selector + Inspector */
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 sm:gap-6">
          {/* Left Column: Repository List */}
          <div className="lg:col-span-5 bg-[#141724] border border-[#23283b] rounded-2xl overflow-hidden flex flex-col max-h-[620px]">
            <div className="p-4 border-b border-[#202538] space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-xs text-emerald-400 font-mono">
                  <CheckCircle2 className="w-4 h-4" />
                  <span>Connected as @{status.github_username}</span>
                </div>
                <button
                  type="button"
                  onClick={() => fetchRepos()}
                  className="p-1.5 rounded-lg bg-[#0f111a] border border-[#252b3f] text-slate-400 hover:text-white"
                  title="Refresh repositories"
                >
                  <RefreshCw className={`w-3.5 h-3.5 ${loadingRepos ? 'animate-spin' : ''}`} />
                </button>
              </div>

              <div className="relative">
                <Search className="w-4 h-4 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Filter repositories..."
                  className="w-full pl-9 pr-3 py-2 bg-[#0f111a] border border-[#252b3f] rounded-lg text-white text-xs placeholder-slate-500 focus:outline-none focus:border-cyan-500"
                />
              </div>
            </div>

            <div className="overflow-y-auto divide-y divide-[#202538] flex-1">
              {loadingRepos ? (
                <div className="p-10 text-center text-xs text-slate-400">Loading repositories...</div>
              ) : filteredRepos.length > 0 ? (
                filteredRepos.map((repo) => {
                  const isSelected = selectedRepo?.id === repo.id;
                  return (
                    <button
                      key={repo.id}
                      type="button"
                      onClick={() => handleSelectRepo(repo)}
                      className={`w-full text-left p-3.5 sm:p-4 transition-colors hover:bg-[#1a1f32] ${
                        isSelected ? 'bg-cyan-500/10 border-l-2 border-l-cyan-400' : ''
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-sm text-white truncate">{repo.full_name}</span>
                        {repo.private ? (
                          <Lock className="w-3.5 h-3.5 text-amber-400 flex-shrink-0" />
                        ) : (
                          <Globe className="w-3.5 h-3.5 text-slate-400 flex-shrink-0" />
                        )}
                      </div>
                      {repo.description && (
                        <p className="text-xs text-slate-400 mt-1 line-clamp-2">{repo.description}</p>
                      )}
                      <div className="flex items-center gap-3 mt-2 text-[11px] font-mono text-slate-500">
                        {repo.language && <span className="text-cyan-400">{repo.language}</span>}
                        <span>Branch: {repo.default_branch}</span>
                      </div>
                    </button>
                  );
                })
              ) : (
                <div className="p-10 text-center text-xs text-slate-500">No matching repositories found.</div>
              )}
            </div>
          </div>

          {/* Right Column: Selected Repo Details, Branch, Structure, & Scan Trigger */}
          <div className="lg:col-span-7 bg-[#141724] border border-[#23283b] rounded-2xl p-4 sm:p-6 flex flex-col justify-between min-h-[420px]">
            {!selectedRepo ? (
              <div className="flex flex-col items-center justify-center flex-1 text-center py-12">
                <FolderTree className="w-12 h-12 text-slate-600 mb-3" />
                <h3 className="text-base font-semibold text-white">Select a Repository</h3>
                <p className="text-xs text-slate-400 max-w-sm mt-1">
                  Choose any repository from the list to inspect its languages, frameworks, auto-detected project type, and folder structure.
                </p>
              </div>
            ) : loadingDetails ? (
              <div className="flex flex-col items-center justify-center flex-1 py-12 gap-3">
                <div className="w-8 h-8 border-4 border-cyan-500/20 border-t-cyan-400 rounded-full animate-spin"></div>
                <span className="text-xs text-slate-400">Inspecting repository tree & detecting project stack...</span>
              </div>
            ) : repoDetails ? (
              <div className="space-y-5">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-[#202538]">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <h2 className="text-lg font-bold text-white truncate">{repoDetails.repo_full_name}</h2>
                      <Badge variant="info" size="xs">{repoDetails.detected_project_type}</Badge>
                    </div>
                    <p className="text-xs text-slate-400 mt-1 font-mono truncate">
                      Commit: {repoDetails.commit_sha.slice(0, 7)}
                      {repoDetails.commit_message ? ` — ${repoDetails.commit_message.split('\n')[0]}` : ''}
                    </p>
                  </div>

                  {/* Branch Selector */}
                  <div className="flex items-center gap-2 flex-shrink-0">
                    <GitBranch className="w-4 h-4 text-cyan-400" />
                    <select
                      value={selectedBranch}
                      onChange={(e) => handleBranchChange(e.target.value)}
                      disabled={analyzing}
                      className="bg-[#0f111a] border border-[#252b3f] text-slate-200 text-xs font-mono py-1.5 px-3 rounded-lg focus:outline-none focus:border-cyan-500"
                    >
                      {branches.map((b) => (
                        <option key={b.name} value={b.name}>
                          {b.name}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                {/* Detected Frameworks & Languages */}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div className="p-3.5 rounded-xl bg-[#0f111a] border border-[#202538] space-y-2">
                    <span className="text-[11px] font-mono uppercase text-slate-400">Detected Frameworks & Stack</span>
                    <div className="flex flex-wrap gap-1.5">
                      {repoDetails.detected_frameworks.map((fw) => (
                        <span
                          key={fw}
                          className="text-[11px] font-mono px-2 py-0.5 rounded bg-purple-500/15 text-purple-300 border border-purple-500/25"
                        >
                          {fw}
                        </span>
                      ))}
                    </div>
                  </div>

                  <div className="p-3.5 rounded-xl bg-[#0f111a] border border-[#202538] space-y-2">
                    <span className="text-[11px] font-mono uppercase text-slate-400">
                      Files ({repoDetails.analyzable_files} analyzable / {repoDetails.total_files} total)
                    </span>
                    <div className="flex flex-wrap gap-1.5">
                      {Object.keys(repoDetails.languages).slice(0, 5).map((lang) => (
                        <span
                          key={lang}
                          className="text-[11px] font-mono px-2 py-0.5 rounded bg-cyan-500/10 text-cyan-300 border border-cyan-500/20"
                        >
                          {lang}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>

                {/* Project Structure Tree Preview */}
                <div className="bg-[#0f111a] border border-[#202538] rounded-xl overflow-hidden">
                  <div className="px-3.5 py-2 border-b border-[#202538] flex items-center justify-between text-xs font-mono text-slate-400">
                    <span className="flex items-center gap-1.5">
                      <FolderTree className="w-3.5 h-3.5 text-cyan-400" />
                      Project Structure Preview
                    </span>
                    <span>{repoDetails.structure.length} entries shown</span>
                  </div>
                  <div className="max-h-48 overflow-y-auto p-3 space-y-1 text-xs font-mono">
                    {repoDetails.structure.slice(0, 60).map((node) => (
                      <div key={node.path} className="flex items-center justify-between text-slate-300 py-0.5">
                        <span className="truncate flex items-center gap-1.5">
                          <FileCode className={`w-3.5 h-3.5 flex-shrink-0 ${node.type === 'tree' ? 'text-amber-400' : 'text-slate-500'}`} />
                          <span className="truncate">{node.path}</span>
                        </span>
                        {node.type === 'blob' && (
                          <span className="text-[10px] text-slate-500 flex-shrink-0 ml-2">
                            {(node.size / 1024).toFixed(1)} KB
                          </span>
                        )}
                      </div>
                    ))}
                  </div>
                </div>

                {/* Analyze CTA */}
                <div className="pt-2 flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3">
                  <span className="text-[11px] text-slate-400">
                    Runs static linters, complexity, cross-file duplication & Gemini AI summary safely in memory.
                  </span>
                  <button
                    type="button"
                    onClick={handleAnalyzeRepo}
                    disabled={analyzing || repoDetails.analyzable_files === 0}
                    className="flex items-center justify-center gap-2 py-2.5 px-5 rounded-lg bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-white font-semibold text-xs sm:text-sm shadow-lg shadow-cyan-500/20 transition-all disabled:opacity-50 min-h-[42px]"
                  >
                    {analyzing ? (
                      <>
                        <div className="w-4 h-4 border-2 border-white/25 border-t-white rounded-full animate-spin"></div>
                        <span>Scanning Repository...</span>
                      </>
                    ) : (
                      <>
                        <Sparkles className="w-4 h-4" />
                        <span>Analyze Repository</span>
                      </>
                    )}
                  </button>
                </div>
              </div>
            ) : null}
          </div>
        </div>
      )}
    </div>
  );
};
