import React, { useState, useEffect } from 'react';
import {
  User,
  Shield,
  Lock,
  Save,
  CheckCircle2,
  AlertCircle,
  Cpu,
  Bot,
  Database,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { authApi } from '../api/authApi';

export const ProfilePage = () => {
  const { user, updateProfile } = useAuth();

  const [fullName, setFullName] = useState(user?.full_name || '');
  const [defaultLanguage, setDefaultLanguage] = useState(
    user?.settings?.default_language || localStorage.getItem('codeguardian_default_lang') || 'python'
  );
  const [emailNotifications, setEmailNotifications] = useState(
    user?.settings?.email_notifications ?? true
  );

  useEffect(() => {
    if (user) {
      if (user.full_name) setFullName(user.full_name);
      const lang = user.settings?.default_language || localStorage.getItem('codeguardian_default_lang');
      if (lang) setDefaultLanguage(lang);
      if (user.settings?.email_notifications !== undefined) {
        setEmailNotifications(user.settings.email_notifications);
      }
    }
  }, [user]);

  const [profileMsg, setProfileMsg] = useState(null);
  const [profileLoading, setProfileLoading] = useState(false);

  // Password change state
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [passwordMsg, setPasswordMsg] = useState(null);
  const [passwordLoading, setPasswordLoading] = useState(false);

  const handleProfileSubmit = async (e) => {
    e.preventDefault();
    setProfileMsg(null);
    setProfileLoading(true);

    try {
      localStorage.setItem('codeguardian_default_lang', defaultLanguage);
      await updateProfile({
        full_name: fullName.trim(),
        settings: {
          preferred_theme: 'dark',
          default_language: defaultLanguage,
          email_notifications: emailNotifications,
        },
      });
      setProfileMsg({ type: 'success', text: 'Profile preferences updated successfully.' });
    } catch (err) {
      setProfileMsg({ type: 'error', text: 'Failed to update profile.' });
    } finally {
      setProfileLoading(false);
    }
  };

  const handlePasswordSubmit = async (e) => {
    e.preventDefault();
    setPasswordMsg(null);

    if (newPassword.length < 8) {
      setPasswordMsg({ type: 'error', text: 'New password must be at least 8 characters long.' });
      return;
    }

    if (newPassword !== confirmPassword) {
      setPasswordMsg({ type: 'error', text: 'New passwords do not match.' });
      return;
    }

    setPasswordLoading(true);
    try {
      await authApi.changePassword({
        current_password: currentPassword,
        new_password: newPassword,
      });
      setPasswordMsg({ type: 'success', text: 'Password changed successfully.' });
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
    } catch (err) {
      const msg = err.response?.data?.detail || 'Current password was incorrect.';
      setPasswordMsg({ type: 'error', text: msg });
    } finally {
      setPasswordLoading(false);
    }
  };

  return (
    <div className="space-y-8 max-w-4xl mx-auto pb-12">
      {/* Header */}
      <div className="pb-4 border-b border-[#202538]">
        <h1 className="text-2xl font-bold text-white tracking-tight flex items-center gap-2">
          <User className="w-6 h-6 text-cyan-400" />
          <span>Developer Profile & System Settings</span>
        </h1>
        <p className="text-sm text-slate-400 mt-1">
          Manage your account credentials, default audit configurations, and system health
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Profile Card */}
        <div className="bg-[#141724] border border-[#23283b] rounded-2xl p-6 shadow-xl space-y-5">
          <div className="flex items-center gap-3 pb-3 border-b border-[#202538]">
            <div className="w-9 h-9 rounded-xl bg-cyan-500/10 border border-cyan-500/20 flex items-center justify-center text-cyan-400">
              <User className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-semibold text-white text-base">Account Information</h3>
              <p className="text-xs text-slate-400">Developer identity and default preferences</p>
            </div>
          </div>

          {profileMsg && (
            <div
              className={`p-3 rounded-lg text-xs flex items-center gap-2 ${
                profileMsg.type === 'success'
                  ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                  : 'bg-rose-500/10 text-rose-400 border border-rose-500/20'
              }`}
            >
              {profileMsg.type === 'success' ? <CheckCircle2 className="w-4 h-4" /> : <AlertCircle className="w-4 h-4" />}
              <span>{profileMsg.text}</span>
            </div>
          )}

          <form onSubmit={handleProfileSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-slate-400 uppercase tracking-wider mb-1.5">
                Full Name
              </label>
              <input
                type="text"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="w-full px-3.5 py-2 bg-[#0f111a] border border-[#252b3f] rounded-lg text-white text-xs focus:outline-none focus:border-cyan-500"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-400 uppercase tracking-wider mb-1.5">
                Username
              </label>
              <input
                type="text"
                value={user?.username || ''}
                disabled
                className="w-full px-3.5 py-2 bg-[#0f111a]/50 border border-[#202538] rounded-lg text-slate-400 text-xs font-mono cursor-not-allowed"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-400 uppercase tracking-wider mb-1.5">
                Email Address
              </label>
              <input
                type="text"
                value={user?.email || ''}
                disabled
                className="w-full px-3.5 py-2 bg-[#0f111a]/50 border border-[#202538] rounded-lg text-slate-400 text-xs font-mono cursor-not-allowed"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-400 uppercase tracking-wider mb-1.5">
                Default Audit Language
              </label>
              <select
                value={defaultLanguage}
                onChange={(e) => setDefaultLanguage(e.target.value)}
                className="w-full px-3.5 py-2 bg-[#0f111a] border border-[#252b3f] rounded-lg text-white text-xs font-mono focus:outline-none focus:border-cyan-500"
              >
                <option value="python">Python</option>
                <option value="javascript">JavaScript</option>
                <option value="java">Java</option>
                <option value="cpp">C / C++</option>
              </select>
            </div>

            <button
              type="submit"
              disabled={profileLoading}
              className="w-full py-2 px-4 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold text-xs transition-colors flex items-center justify-center gap-2 mt-4 disabled:opacity-50"
            >
              <Save className="w-3.5 h-3.5" />
              <span>{profileLoading ? 'Saving...' : 'Save Preferences'}</span>
            </button>
          </form>
        </div>

        {/* Security / Password Card */}
        <div className="bg-[#141724] border border-[#23283b] rounded-2xl p-6 shadow-xl space-y-5">
          <div className="flex items-center gap-3 pb-3 border-b border-[#202538]">
            <div className="w-9 h-9 rounded-xl bg-purple-500/10 border border-purple-500/20 flex items-center justify-center text-purple-400">
              <Lock className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-semibold text-white text-base">Security & Password</h3>
              <p className="text-xs text-slate-400">Update your bcrypt hashed password</p>
            </div>
          </div>

          {passwordMsg && (
            <div
              className={`p-3 rounded-lg text-xs flex items-center gap-2 ${
                passwordMsg.type === 'success'
                  ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                  : 'bg-rose-500/10 text-rose-400 border border-rose-500/20'
              }`}
            >
              {passwordMsg.type === 'success' ? <CheckCircle2 className="w-4 h-4" /> : <AlertCircle className="w-4 h-4" />}
              <span>{passwordMsg.text}</span>
            </div>
          )}

          <form onSubmit={handlePasswordSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-slate-400 uppercase tracking-wider mb-1.5">
                Current Password
              </label>
              <input
                type="password"
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                placeholder="••••••••••••"
                required
                className="w-full px-3.5 py-2 bg-[#0f111a] border border-[#252b3f] rounded-lg text-white text-xs focus:outline-none focus:border-cyan-500"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-400 uppercase tracking-wider mb-1.5">
                New Password (Min 8 chars)
              </label>
              <input
                type="password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                placeholder="••••••••••••"
                required
                className="w-full px-3.5 py-2 bg-[#0f111a] border border-[#252b3f] rounded-lg text-white text-xs focus:outline-none focus:border-cyan-500"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-400 uppercase tracking-wider mb-1.5">
                Confirm New Password
              </label>
              <input
                type="password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="••••••••••••"
                required
                className="w-full px-3.5 py-2 bg-[#0f111a] border border-[#252b3f] rounded-lg text-white text-xs focus:outline-none focus:border-cyan-500"
              />
            </div>

            <button
              type="submit"
              disabled={passwordLoading}
              className="w-full py-2 px-4 rounded-lg bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 text-white font-medium text-xs shadow-md shadow-purple-500/20 transition-all flex items-center justify-center gap-2 mt-4 disabled:opacity-50"
            >
              <Shield className="w-3.5 h-3.5" />
              <span>{passwordLoading ? 'Updating Password...' : 'Update Password'}</span>
            </button>
          </form>
        </div>
      </div>

      {/* System Infrastructure Status Banner */}
      <div className="bg-[#141724] border border-[#23283b] rounded-2xl p-6 shadow-xl space-y-4">
        <h3 className="font-semibold text-white text-sm tracking-tight flex items-center gap-2">
          <span>Audit Engine & System Architecture</span>
        </h3>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs font-mono">
          <div className="p-3.5 rounded-xl bg-[#0f111a] border border-[#202538] flex items-start gap-3">
            <Bot className="w-4 h-4 text-purple-400 mt-0.5 flex-shrink-0" />
            <div>
              <span className="text-white font-semibold block">Google Gemini API</span>
              <span className="text-slate-400 text-[11px]">Model: gemini-1.5-flash</span>
              <span className="text-emerald-400 text-[10px] block mt-1">Structured JSON Engine</span>
            </div>
          </div>

          <div className="p-3.5 rounded-xl bg-[#0f111a] border border-[#202538] flex items-start gap-3">
            <Cpu className="w-4 h-4 text-blue-400 mt-0.5 flex-shrink-0" />
            <div>
              <span className="text-white font-semibold block">Deterministic Linters</span>
              <span className="text-slate-400 text-[11px]">Ruff 0.17 + Node Compiler</span>
              <span className="text-cyan-400 text-[10px] block mt-1">Zero-Hallucination AST</span>
            </div>
          </div>

          <div className="p-3.5 rounded-xl bg-[#0f111a] border border-[#202538] flex items-start gap-3">
            <Database className="w-4 h-4 text-emerald-400 mt-0.5 flex-shrink-0" />
            <div>
              <span className="text-white font-semibold block">Storage Engine</span>
              <span className="text-slate-400 text-[11px]">Motor Async + MongoDB</span>
              <span className="text-emerald-400 text-[10px] block mt-1">Multi-Tenant Secured</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
