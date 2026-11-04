import axiosClient from './axiosClient';

export const reviewApi = {
  submitReview: async (reviewData) => {
    const response = await axiosClient.post('/reviews', reviewData);
    return response.data;
  },

  listReviews: async (params = {}) => {
    const response = await axiosClient.get('/reviews', { params });
    return response.data;
  },

  getReviewDetail: async (reviewId) => {
    const response = await axiosClient.get(`/reviews/${reviewId}`);
    return response.data;
  },

  getOptimizedCode: async (reviewId) => {
    const response = await axiosClient.get(`/reviews/${reviewId}/optimized`);
    return response.data;
  },

  deleteReview: async (reviewId) => {
    const response = await axiosClient.delete(`/reviews/${reviewId}`);
    return response.data;
  },

  deleteAllReviews: async () => {
    const response = await axiosClient.delete('/reviews');
    return response.data;
  },

  getNextTitle: async () => {
    const response = await axiosClient.get('/reviews/next-title');
    return response.data;
  },

  downloadPdf: async (reviewId) => {
    const response = await axiosClient.get(`/reviews/${reviewId}/pdf`, {
      responseType: 'blob',
    });
    // Create blob link and trigger browser download
    const url = window.URL.createObjectURL(new Blob([response.data], { type: 'application/pdf' }));
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', `CodeGuardian_Audit_${reviewId.substring(0, 8)}.pdf`);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  },
};
