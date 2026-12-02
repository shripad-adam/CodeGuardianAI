import axiosClient from './axiosClient';

export const githubApi = {
  getStatus: async () => {
    const response = await axiosClient.get('/github/status');
    return response.data;
  },

  getAuthUrl: async () => {
    const response = await axiosClient.get('/github/auth/url');
    return response.data;
  },

  completeCallback: async (code, state) => {
    const response = await axiosClient.post('/github/auth/callback', { code, state });
    return response.data;
  },

  connectWithPat: async (token) => {
    const response = await axiosClient.post('/github/auth/pat', { token });
    return response.data;
  },

  disconnect: async () => {
    const response = await axiosClient.delete('/github/disconnect');
    return response.data;
  },

  listRepos: async (params = {}) => {
    const response = await axiosClient.get('/github/repos', { params });
    return response.data;
  },

  listBranches: async (owner, repo) => {
    const response = await axiosClient.get(`/github/repos/${owner}/${repo}/branches`);
    return response.data;
  },

  getRepoDetails: async (owner, repo, branch) => {
    const response = await axiosClient.get(`/github/repos/${owner}/${repo}/details`, {
      params: branch ? { branch } : {},
    });
    return response.data;
  },

  analyzeRepository: async ({ owner, repo, branch }) => {
    const response = await axiosClient.post(
      '/github/analyze',
      { owner, repo, branch },
      { timeout: 300000 }
    );
    return response.data;
  },

  listAnalyses: async (params = {}) => {
    const response = await axiosClient.get('/github/analyses', { params });
    return response.data;
  },

  getAnalysisDetail: async (analysisId) => {
    const response = await axiosClient.get(`/github/analyses/${analysisId}`);
    return response.data;
  },

  deleteAnalysis: async (analysisId) => {
    const response = await axiosClient.delete(`/github/analyses/${analysisId}`);
    return response.data;
  },

  compareCommits: async (baseId, targetId) => {
    const response = await axiosClient.get('/github/compare', {
      params: { base_id: baseId, target_id: targetId },
    });
    return response.data;
  },

  downloadAnalysisPdf: async (analysisId, repoName = 'Repository') => {
    const response = await axiosClient.get(`/github/analyses/${analysisId}/pdf`, {
      responseType: 'blob',
    });
    const safeName = repoName.replace(/[^a-zA-Z0-9._-]+/g, '_');
    const url = window.URL.createObjectURL(new Blob([response.data], { type: 'application/pdf' }));
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', `CodeGuardian_Repo_${safeName}_${analysisId.substring(0, 8)}.pdf`);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  },
};
