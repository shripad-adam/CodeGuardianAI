import React, { useEffect, useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import {
  History,
  Search,
  Filter,
  Code2,
  Trash2,
  Download,
  ExternalLink,
  ChevronLeft,
  ChevronRight,
  Sparkles,
} from 'lucide-react';

import { reviewApi } from '../api/reviewApi';
import { Badge } from '../components/common/Badge';

export const HistoryPage = () => {
  const navigate = useNavigate();

  const [reviews, setReviews] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [languageFilter, setLanguageFilter] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const [isDeletingAll, setIsDeletingAll] = useState(false);

  const fetchReviews = async () => {
    setLoading(true);
    try {
      const params = {
        page,
        page_size: 10,
      };
      if (languageFilter) params.language = languageFilter;

      const data = await reviewApi.listReviews(params);
      setReviews(data.items || []);
      setTotal(data.total || 0);
      setTotalPages(data.total_pages || 1);
    } catch (err) {
      console.error('Failed to load review history:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchReviews();
  }, [page, languageFilter]);

  const handleDelete = async (id, title) => {
    if (!window.confirm(`Are you sure you want to delete review "${title}"?`)) return;
    try {
      await reviewApi.deleteReview(id);
      fetchReviews();
    } catch (err) {
      console.error('Failed to delete review:', err);
    }
  };

  const handleDeleteAll = async () => {
    if (total === 0) return;
    const confirmed = window.confirm(
      `Are you sure you want to delete ALL ${total} reviews?\n\nThis will permanently delete all code reviews, detected findings, scorecards, and AI diffs. This action cannot be undone.`
    );
    if (!confirmed) return;

    setIsDeletingAll(true);
    try {
      await reviewApi.deleteAllReviews();
      setPage(1);
      fetchReviews();
    } catch (err) {
      console.error('Failed to delete all reviews:', err);
    } finally {
      setIsDeletingAll(false);
    }
  };

  const handleDownloadPdf = async (id) => {
    try {
      await reviewApi.downloadPdf(id);
    } catch (err) {
      console.error('Failed to download PDF:', err);
    }
  };

  const filteredReviews = reviews.filter((r) =>
    r.title.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="space-y-4 sm:space-y-6 w-full min-w-0">
      {/* Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 sm:gap-4 pb-4 border-b border-[#202538]">
        <div>
          <h1 className="text-xl sm:text-2xl font-bold text-white tracking-tight flex items-center gap-2 flex-wrap">
            <History className="w-5 h-5 sm:w-6 sm:h-6 text-cyan-400 flex-shrink-0" />
            <span>Review History Audit Log</span>
          </h1>
          <p className="text-xs sm:text-sm text-slate-400 mt-1">
            Complete archive of source code reviews, scorecards, and optimization reports
          </p>
        </div>

        <div className="flex items-center gap-2.5 sm:gap-3 w-full sm:w-auto flex-wrap">
          {total > 0 && (
            <button
              onClick={handleDeleteAll}
              disabled={isDeletingAll}
              className="flex-1 sm:flex-initial flex items-center justify-center gap-1.5 py-2 px-3 sm:px-3.5 rounded-lg bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 hover:text-rose-300 border border-rose-500/30 text-xs font-medium transition-all disabled:opacity-50 min-h-[38px]"
              title="Delete all reviews permanently"
            >
              <Trash2 className="w-3.5 h-3.5 flex-shrink-0" />
              <span>{isDeletingAll ? 'Deleting...' : 'Delete All'}</span>
            </button>
          )}

          <Link
            to="/reviews/new"
            className="flex-1 sm:flex-initial flex items-center justify-center gap-2 py-2 px-3.5 sm:px-4 rounded-lg bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-white font-medium text-xs shadow-md shadow-cyan-500/20 transition-all min-h-[38px]"
          >
            <Sparkles className="w-3.5 h-3.5 flex-shrink-0" />
            <span>New Review</span>
          </Link>
        </div>
      </div>

      {/* Search & Filter Bar */}
      <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3 bg-[#141724] border border-[#23283b] rounded-xl p-3">
        <div className="relative w-full sm:w-80">
          <Search className="w-4 h-4 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search reviews by title..."
            className="w-full pl-9 pr-4 py-2 bg-[#0f111a] border border-[#252b3f] rounded-lg text-white placeholder-slate-500 text-xs focus:outline-none focus:border-cyan-500 transition-colors min-h-[38px]"
          />
        </div>

        <div className="flex items-center justify-between sm:justify-start gap-2 w-full sm:w-auto">
          <div className="flex items-center gap-1.5">
            <Filter className="w-4 h-4 text-slate-400 flex-shrink-0" />
            <select
              value={languageFilter}
              onChange={(e) => {
                setLanguageFilter(e.target.value);
                setPage(1);
              }}
              className="bg-[#0f111a] border border-[#252b3f] text-slate-300 text-xs font-mono py-2 px-3 rounded-lg focus:outline-none focus:border-cyan-500 cursor-pointer min-h-[38px]"
            >
              <option value="">All Project Types</option>
              <option value="python">Python</option>
              <option value="java">Java</option>
              <option value="javascript">JavaScript</option>
              <option value="react">React.js</option>
              <option value="nodejs">Node.js</option>
              <option value="c">C</option>
              <option value="cpp">C++</option>
              <option value="mern">MERN Stack</option>
            </select>
          </div>

          <span className="text-xs font-mono text-slate-500 ml-2 whitespace-nowrap">
            {total} audits
          </span>
        </div>
      </div>

      {/* Reviews Section */}
      <div className="bg-[#141724] border border-[#23283b] rounded-xl overflow-hidden shadow-xl">
        {loading ? (
          <div className="flex items-center justify-center p-16">
            <div className="w-8 h-8 border-3 border-cyan-500/20 border-t-cyan-400 rounded-full animate-spin"></div>
          </div>
        ) : filteredReviews.length > 0 ? (
          <>
            {/* Mobile View: Responsive Cards (< 640px) */}
            <div className="block sm:hidden divide-y divide-[#202538]">
              {filteredReviews.map((r) => {
                const score = r.overall_score;
                const scoreVariant = score >= 80 ? 'success' : score >= 50 ? 'major' : 'critical';

                return (
                  <div key={r.id} className="p-4 space-y-3 hover:bg-[#1a1f30] transition-colors">
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex items-center gap-2 min-w-0">
                        <Code2 className="w-4 h-4 text-cyan-400 flex-shrink-0" />
                        <h4 className="font-medium text-white text-sm truncate">{r.title}</h4>
                      </div>
                      <Badge variant={scoreVariant} size="xs">
                        {score}/100
                      </Badge>
                    </div>

                    <div className="flex items-center justify-between text-xs text-slate-400 font-mono">
                      <span className="uppercase px-1.5 py-0.5 rounded bg-[#1f2538] border border-[#2a324b] text-[10px] text-slate-300">
                        {r.language}
                      </span>
                      <span>{r.line_count} lines</span>
                      <span>
                        {r.total_issues} issues
                        {r.critical_count > 0 && <span className="text-rose-400 font-bold ml-1">({r.critical_count} crit)</span>}
                      </span>
                    </div>

                    <div className="flex items-center justify-between pt-1 border-t border-[#1e2336]">
                      <span className="text-[11px] text-slate-500">
                        {new Date(r.created_at).toLocaleDateString()}
                      </span>
                      <div className="flex items-center gap-1">
                        <button
                          onClick={() => navigate(`/reviews/${r.id}`)}
                          className="px-2.5 py-1 text-xs font-medium rounded-md bg-cyan-500/10 text-cyan-400 hover:bg-cyan-500/20 border border-cyan-500/20 transition-colors"
                        >
                          View
                        </button>
                        <button
                          onClick={() => handleDownloadPdf(r.id)}
                          className="p-1.5 rounded-md hover:bg-blue-500/10 text-slate-400 hover:text-blue-400 transition-colors"
                          title="Download PDF"
                          aria-label="Download PDF report"
                        >
                          <Download className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => handleDelete(r.id, r.title)}
                          className="p-1.5 rounded-md hover:bg-rose-500/10 text-slate-400 hover:text-rose-400 transition-colors"
                          title="Delete Review"
                          aria-label="Delete review"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>

            {/* Tablet & Desktop View: Table (>= 640px) */}
            <div className="hidden sm:block overflow-x-auto">
              <table className="w-full text-left text-sm text-slate-300">
                <thead className="bg-[#0f111a] text-xs font-mono uppercase text-slate-400 border-b border-[#202538]">
                  <tr>
                    <th className="px-6 py-3.5">Review Title</th>
                    <th className="px-6 py-3.5">Language</th>
                    <th className="px-6 py-3.5">Lines</th>
                    <th className="px-6 py-3.5">Quality Score</th>
                    <th className="px-6 py-3.5">Issues Detected</th>
                    <th className="px-6 py-3.5">Date</th>
                    <th className="px-6 py-3.5 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#202538]">
                  {filteredReviews.map((r) => {
                    const score = r.overall_score;
                    const scoreVariant = score >= 80 ? 'success' : score >= 50 ? 'major' : 'critical';

                    return (
                      <tr key={r.id} className="hover:bg-[#1a1f30] transition-colors">
                        <td className="px-6 py-4 font-medium text-white flex items-center gap-2.5">
                          <Code2 className="w-4 h-4 text-cyan-400 flex-shrink-0" />
                          <span className="truncate max-w-xs">{r.title}</span>
                        </td>
                        <td className="px-6 py-4">
                          <span className="font-mono text-xs text-slate-300 uppercase px-2 py-0.5 rounded bg-[#1f2538] border border-[#2a324b]">
                            {r.language}
                          </span>
                        </td>
                        <td className="px-6 py-4 font-mono text-xs text-slate-400">{r.line_count}</td>
                        <td className="px-6 py-4">
                          <Badge variant={scoreVariant}>{score}/100</Badge>
                        </td>
                        <td className="px-6 py-4">
                          <span className="font-mono text-xs text-slate-300">
                            {r.total_issues}{' '}
                            {r.critical_count > 0 && (
                              <span className="text-rose-400 font-bold">({r.critical_count} critical)</span>
                            )}
                          </span>
                        </td>
                        <td className="px-6 py-4 text-xs text-slate-400">
                          {new Date(r.created_at).toLocaleDateString()} {new Date(r.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                        </td>
                        <td className="px-6 py-4 text-right">
                          <div className="flex items-center justify-end gap-1.5">
                            <button
                              onClick={() => navigate(`/reviews/${r.id}`)}
                              className="p-1.5 rounded-md hover:bg-cyan-500/10 text-slate-400 hover:text-cyan-400 transition-colors"
                              title="View Full Audit"
                              aria-label="View audit details"
                            >
                              <ExternalLink className="w-4 h-4" />
                            </button>
                            <button
                              onClick={() => handleDownloadPdf(r.id)}
                              className="p-1.5 rounded-md hover:bg-blue-500/10 text-slate-400 hover:text-blue-400 transition-colors"
                              title="Download PDF"
                              aria-label="Download PDF report"
                            >
                              <Download className="w-4 h-4" />
                            </button>
                            <button
                              onClick={() => handleDelete(r.id, r.title)}
                              className="p-1.5 rounded-md hover:bg-rose-500/10 text-slate-400 hover:text-rose-400 transition-colors"
                              title="Delete Review"
                              aria-label="Delete review"
                            >
                              <Trash2 className="w-4 h-4" />
                            </button>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </>
        ) : (
          <div className="p-8 sm:p-12 text-center">
            <Code2 className="w-10 h-10 text-slate-600 mx-auto mb-2" />
            <h4 className="text-base font-semibold text-white">No Reviews Found</h4>
            <p className="text-xs text-slate-400 mt-1 max-w-sm mx-auto mb-4">
              {searchQuery || languageFilter
                ? 'No code reviews matched your search criteria.'
                : 'You have not submitted any code reviews yet.'}
            </p>
            <Link
              to="/reviews/new"
              className="inline-flex items-center gap-2 py-2 px-4 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-medium text-xs transition-colors"
            >
              <Sparkles className="w-3.5 h-3.5" />
              <span>Submit Code for Review</span>
            </Link>
          </div>
        )}

        {/* Pagination Bar */}
        {totalPages > 1 && (
          <div className="p-3.5 sm:p-4 border-t border-[#202538] flex items-center justify-between text-xs text-slate-400">
            <span>
              Page {page} of {totalPages}
            </span>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setPage(Math.max(1, page - 1))}
                disabled={page <= 1}
                className="p-1.5 sm:p-2 rounded-lg bg-[#0f111a] border border-[#252b3f] hover:text-white disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
                aria-label="Previous page"
              >
                <ChevronLeft className="w-4 h-4" />
              </button>
              <button
                onClick={() => setPage(Math.min(totalPages, page + 1))}
                disabled={page >= totalPages}
                className="p-1.5 sm:p-2 rounded-lg bg-[#0f111a] border border-[#252b3f] hover:text-white disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
                aria-label="Next page"
              >
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
