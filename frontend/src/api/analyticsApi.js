import axiosClient from './axiosClient';

export const analyticsApi = {
  getDashboardMetrics: async () => {
    const response = await axiosClient.get('/analytics/dashboard');
    return response.data;
  },
};
