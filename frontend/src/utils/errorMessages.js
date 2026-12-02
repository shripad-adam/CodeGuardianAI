/**
 * Extracts a clear, user-friendly, professional error message from Axios/API errors.
 */
export function getFriendlyErrorMessage(err, fallback = 'We could not complete your request. Please try again.') {
  if (!err) return fallback;

  // Network / timeout issues
  if (err.code === 'ECONNABORTED' || (typeof err.message === 'string' && err.message.toLowerCase().includes('timeout'))) {
    return 'The request timed out while waiting for analysis to complete. Larger repositories may take longer—please try again.';
  }

  if (!err.response) {
    return 'Unable to reach the CodeGuardian AI server. Please check your internet connection and verify the backend service is running.';
  }

  const status = err.response.status;
  const detail = err.response.data?.detail;

  if (status === 429) {
    return typeof detail === 'string' && detail
      ? detail
      : 'You have reached the temporary request rate limit. Please wait a moment and try again.';
  }

  if (status === 503) {
    return typeof detail === 'string' && detail
      ? detail
      : 'The service is temporarily unavailable. Please try again in a few moments.';
  }

  if (status >= 500) {
    return typeof detail === 'string' && detail && !detail.toLowerCase().includes('traceback')
      ? detail
      : 'We encountered an unexpected server issue while processing your request. Please try again shortly.';
  }

  if (typeof detail === 'string' && detail.trim()) {
    return detail.trim();
  }

  if (Array.isArray(detail) && detail.length > 0) {
    const firstMsg = detail[0]?.msg;
    if (firstMsg) {
      return `Please check your input: ${firstMsg}`;
    }
  }

  return fallback;
}
