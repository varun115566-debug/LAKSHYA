import { useCallback, useEffect, useState } from 'react';
import { BellRing, Lock, Plus, Save, Send, Trash2 } from 'lucide-react';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import { api } from '../services/apiClient';
import { COMMON_TIMEZONES } from '../utils/dateUtils';
import { isWebPushSupported, subscribeDeviceForPush } from '../utils/pushNotifications';

const COLOR_PRESETS = [
  '#4F46E5',
  '#0EA5E9',
  '#10B981',
  '#14B8A6',
  '#F59E0B',
  '#EC4899',
  '#8B5CF6',
  '#F97316',
];

export function SettingsPage() {
  const { workspace, accessToken, refreshWorkspace } = useAuth();
  const { setThemeMode } = useTheme();

  const [fullName, setFullName] = useState('');
  const [timezone, setTimezone] = useState('UTC');
  const [bio, setBio] = useState('');
  const [profileStatus, setProfileStatus] = useState('');
  const [savingProfile, setSavingProfile] = useState(false);

  const [theme, setTheme] = useState('light');
  const [dailyReminderTime, setDailyReminderTime] = useState('08:00');
  const [emailNotifications, setEmailNotifications] = useState(true);
  const [pushNotifications, setPushNotifications] = useState(true);
  const [aiSuggestionsEnabled, setAiSuggestionsEnabled] = useState(true);
  const [prefsStatus, setPrefsStatus] = useState('');
  const [savingPrefs, setSavingPrefs] = useState(false);

  const [categories, setCategories] = useState([]);
  const [loadingCats, setLoadingCats] = useState(true);
  const [newCatName, setNewCatName] = useState('');
  const [newCatColor, setNewCatColor] = useState('#4F46E5');
  const [catError, setCatError] = useState('');
  const [creatingCat, setCreatingCat] = useState(false);

  const [pushStatus, setPushStatus] = useState('');
  const [pushInfo, setPushInfo] = useState(null);
  const [pushBusy, setPushBusy] = useState(false);

  useEffect(() => {
    if (!workspace) return;
    setFullName(workspace.profile?.full_name || '');
    setTimezone(workspace.profile?.timezone || 'UTC');
    setBio(workspace.profile?.bio || '');

    setTheme(workspace.preferences?.theme || 'light');
    setDailyReminderTime((workspace.preferences?.daily_plan_reminder_time || '08:00').slice(0, 5));
    setEmailNotifications(Boolean(workspace.preferences?.email_notifications));
    setPushNotifications(Boolean(workspace.preferences?.push_notifications));
    setAiSuggestionsEnabled(Boolean(workspace.preferences?.ai_suggestions_enabled));
  }, [workspace]);

  const loadCategories = useCallback(async () => {
    if (!accessToken) return;
    setLoadingCats(true);
    setCatError('');
    try {
      const data = await api.listCategories(accessToken);
      setCategories(data);
    } catch (err) {
      setCatError(err.message || 'Failed to load categories.');
    } finally {
      setLoadingCats(false);
    }
  }, [accessToken]);

  const loadPushInfo = useCallback(async () => {
    if (!accessToken) return;
    try {
      const info = await api.getPushStatus(accessToken);
      setPushInfo(info);
    } catch {
      // Ignore quietly if offline
    }
  }, [accessToken]);

  useEffect(() => {
    loadCategories();
    loadPushInfo();
  }, [loadCategories, loadPushInfo]);

  const handleSaveProfile = async (e) => {
    e.preventDefault();
    setSavingProfile(true);
    setProfileStatus('');
    try {
      await api.updateProfile(accessToken, { full_name: fullName, timezone, bio });
      await Promise.all([refreshWorkspace(), loadPushInfo()]);
      setProfileStatus('Profile saved.');
    } catch (err) {
      setProfileStatus(`Error: ${err.message}`);
    } finally {
      setSavingProfile(false);
    }
  };

  const handleSavePreferences = async (e) => {
    e.preventDefault();
    setSavingPrefs(true);
    setPrefsStatus('');
    try {
      await api.updatePreferences(accessToken, {
        theme,
        daily_plan_reminder_time: dailyReminderTime,
        email_notifications: emailNotifications,
        push_notifications: pushNotifications,
        ai_suggestions_enabled: aiSuggestionsEnabled,
      });
      setThemeMode(theme);
      await Promise.all([refreshWorkspace(), loadPushInfo()]);
      setPrefsStatus('Preferences saved.');
    } catch (err) {
      setPrefsStatus(`Error: ${err.message}`);
    } finally {
      setSavingPrefs(false);
    }
  };

  const handleCreateCategory = async (e) => {
    e.preventDefault();
    if (!newCatName.trim()) return;
    setCreatingCat(true);
    setCatError('');
    try {
      const created = await api.createCategory(accessToken, {
        name: newCatName.trim(),
        color: newCatColor,
        icon: 'folder',
      });
      setCategories((prev) => [...prev, created]);
      setNewCatName('');
      await refreshWorkspace();
    } catch (err) {
      setCatError(err.message || 'Failed to create category.');
    } finally {
      setCreatingCat(false);
    }
  };

  const handleDeleteCategory = async (categoryId) => {
    setCatError('');
    try {
      await api.deleteCategory(accessToken, categoryId);
      setCategories((prev) => prev.filter((item) => item.id !== categoryId));
      await refreshWorkspace();
    } catch (err) {
      setCatError(err.message || 'Failed to delete category.');
    }
  };

  const handleEnablePush = async () => {
    setPushBusy(true);
    setPushStatus('');
    try {
      await subscribeDeviceForPush(accessToken);
      setPushNotifications(true);
      await api.updatePreferences(accessToken, { push_notifications: true });
      await Promise.all([refreshWorkspace(), loadPushInfo()]);
      setPushStatus('Push notifications enabled on this device!');
    } catch (err) {
      setPushStatus(`Error: ${err.message}`);
    } finally {
      setPushBusy(false);
    }
  };

  const handleTestPush = async () => {
    setPushBusy(true);
    setPushStatus('');
    try {
      const res = await api.sendTestPush(accessToken);
      setPushStatus(`Test notification sent: ${res.body}`);
    } catch (err) {
      setPushStatus(`Error: ${err.message}`);
    } finally {
      setPushBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold tracking-tight text-slate-900 dark:text-white">
          Profile &amp; Settings
        </h2>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Manage your account profile, timezone, preferences, and life categories.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Profile Form */}
        <form onSubmit={handleSaveProfile} className="lakshya-card space-y-4 p-6">
          <h3 className="text-base font-semibold text-slate-900 dark:text-white">Profile</h3>

          <div>
            <label htmlFor="profileName" className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
              Full name
            </label>
            <input
              id="profileName"
              className="lakshya-input"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Your name"
            />
          </div>

          <div>
            <label htmlFor="profileTz" className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
              Timezone
            </label>
            <select
              id="profileTz"
              className="lakshya-input"
              value={timezone}
              onChange={(e) => setTimezone(e.target.value)}
            >
              {COMMON_TIMEZONES.map((tz) => (
                <option key={tz} value={tz}>
                  {tz}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="profileBio" className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
              Focus note
            </label>
            <textarea
              id="profileBio"
              rows={3}
              className="lakshya-input resize-none"
              value={bio}
              onChange={(e) => setBio(e.target.value)}
              placeholder="What matters most to you this year?"
            />
          </div>

          <div className="flex items-center justify-between gap-3 pt-1">
            <p className="text-xs font-medium text-slate-500 dark:text-slate-400">{profileStatus}</p>
            <button type="submit" className="lakshya-btn-primary" disabled={savingProfile}>
              <Save className="h-4 w-4" />
              {savingProfile ? 'Saving...' : 'Save profile'}
            </button>
          </div>
        </form>

        {/* Preferences Form */}
        <form onSubmit={handleSavePreferences} className="lakshya-card space-y-4 p-6">
          <h3 className="text-base font-semibold text-slate-900 dark:text-white">Preferences</h3>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="themeSelect" className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
                Theme
              </label>
              <select
                id="themeSelect"
                className="lakshya-input"
                value={theme}
                onChange={(e) => setTheme(e.target.value)}
              >
                <option value="light">Light (default)</option>
                <option value="dark">Dark</option>
                <option value="system">System</option>
              </select>
            </div>

            <div>
              <label htmlFor="dailyReminder" className="mb-1.5 block text-sm font-medium text-slate-700 dark:text-slate-300">
                Daily plan reminder
              </label>
              <input
                id="dailyReminder"
                type="time"
                className="lakshya-input"
                value={dailyReminderTime}
                onChange={(e) => setDailyReminderTime(e.target.value)}
              />
            </div>
          </div>

          <div className="space-y-3 pt-1">
            <label className="flex items-center justify-between gap-3 text-sm text-slate-700 dark:text-slate-300">
              <span>Email notifications</span>
              <input
                type="checkbox"
                checked={emailNotifications}
                onChange={(e) => setEmailNotifications(e.target.checked)}
                className="h-4 w-4 rounded border-slate-300 text-brand-600 focus:ring-brand-500"
              />
            </label>
            <label className="flex items-center justify-between gap-3 text-sm text-slate-700 dark:text-slate-300">
              <span>Push notifications</span>
              <input
                type="checkbox"
                checked={pushNotifications}
                onChange={(e) => setPushNotifications(e.target.checked)}
                className="h-4 w-4 rounded border-slate-300 text-brand-600 focus:ring-brand-500"
              />
            </label>
            <label className="flex items-center justify-between gap-3 text-sm text-slate-700 dark:text-slate-300">
              <span>Proactive AI suggestions (always require approval)</span>
              <input
                type="checkbox"
                checked={aiSuggestionsEnabled}
                onChange={(e) => setAiSuggestionsEnabled(e.target.checked)}
                className="h-4 w-4 rounded border-slate-300 text-brand-600 focus:ring-brand-500"
              />
            </label>
          </div>

          <div className="flex items-center justify-between gap-3 pt-2">
            <p className="text-xs font-medium text-slate-500 dark:text-slate-400">{prefsStatus}</p>
            <button type="submit" className="lakshya-btn-primary" disabled={savingPrefs}>
              <Save className="h-4 w-4" />
              {savingPrefs ? 'Saving...' : 'Save preferences'}
            </button>
          </div>
        </form>
      </div>

      {/* Smart Daily Focus Push Notifications */}
      <section className="lakshya-card space-y-3 p-6">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <BellRing className="h-4 w-4 text-brand-600 dark:text-brand-400" />
              <h3 className="text-base font-semibold text-slate-900 dark:text-white">
                Smart Daily Push Notification
              </h3>
              {pushInfo?.push_enabled && pushInfo?.active_devices > 0 && (
                <span className="inline-flex items-center rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-300">
                  Saved on Account
                </span>
              )}
            </div>
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
              Every day at your chosen reminder time (<strong>{dailyReminderTime}</strong> in{' '}
              <strong>{timezone}</strong>), LAKSHYA sends you a free push notification with your{' '}
              <strong>highest-priority task with the shortest deadline</strong> highlighted in bold.
            </p>
          </div>

          <div className="flex w-full flex-col gap-2 sm:w-auto sm:flex-row">
            <button
              type="button"
              disabled={pushBusy || !isWebPushSupported()}
              onClick={handleEnablePush}
              className="lakshya-btn-primary w-full py-2 text-xs sm:w-auto"
            >
              <BellRing className="h-3.5 w-3.5" />
              {pushInfo?.active_devices > 0 ? 'Notifications Enabled (Re-sync)' : 'Enable on This Device'}
            </button>
            <button
              type="button"
              disabled={pushBusy || !isWebPushSupported()}
              onClick={handleTestPush}
              className="lakshya-btn-secondary w-full py-2 text-xs sm:w-auto"
            >
              <Send className="h-3.5 w-3.5" />
              Send Test (Top Task)
            </button>
          </div>
        </div>

        {pushInfo && (
          <div className="grid grid-cols-2 gap-2 rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs dark:border-slate-800 dark:bg-slate-900/60 sm:grid-cols-4">
            <div>
              <p className="text-slate-500 dark:text-slate-400">Saved Timezone</p>
              <p className="font-semibold text-slate-900 dark:text-white">
                {pushInfo.timezone} ({pushInfo.local_time_now})
              </p>
            </div>
            <div>
              <p className="text-slate-500 dark:text-slate-400">Saved Time</p>
              <p className="font-semibold text-slate-900 dark:text-white">
                {pushInfo.reminder_time || 'Not set'} · {pushInfo.push_enabled ? 'ON' : 'OFF'}
              </p>
            </div>
            <div>
              <p className="text-slate-500 dark:text-slate-400">Devices / Sent Today</p>
              <p className="font-semibold text-slate-900 dark:text-white">
                {pushInfo.active_devices} device(s) · {pushInfo.sent_today ? 'Sent' : 'Waiting'}
              </p>
            </div>
            <div>
              <p className="text-slate-500 dark:text-slate-400">Next Top Task</p>
              <p className="truncate font-semibold text-slate-900 dark:text-white">
                {pushInfo.top_task_title || 'No pending tasks'}
              </p>
            </div>
          </div>
        )}

        {!isWebPushSupported() && (
          <p className="text-xs text-amber-600 dark:text-amber-400">
            Web Push is not supported in this browser. On iPhone, add LAKSHYA to your Home Screen
            first (iOS 16.4+).
          </p>
        )}
        {pushStatus && (
          <p className="text-xs font-medium text-slate-600 dark:text-slate-300">{pushStatus}</p>
        )}
      </section>

      {/* Categories Manager */}
      <section className="lakshya-card p-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h3 className="text-base font-semibold text-slate-900 dark:text-white">Categories</h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              9 built-in default categories plus your own custom categories stored in Supabase.
            </p>
          </div>
        </div>

        <form onSubmit={handleCreateCategory} className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-center">
          <input
            type="text"
            className="lakshya-input sm:max-w-xs"
            placeholder="New category name (e.g. Reading)"
            value={newCatName}
            onChange={(e) => setNewCatName(e.target.value)}
            maxLength={60}
          />
          <div className="flex items-center gap-1.5">
            {COLOR_PRESETS.map((color) => (
              <button
                key={color}
                type="button"
                aria-label={`Select color ${color}`}
                onClick={() => setNewCatColor(color)}
                className={`h-7 w-7 rounded-full transition ${
                  newCatColor === color ? 'ring-2 ring-slate-900 ring-offset-2 dark:ring-white dark:ring-offset-slate-900' : ''
                }`}
                style={{ backgroundColor: color }}
              />
            ))}
          </div>
          <button type="submit" className="lakshya-btn-primary shrink-0" disabled={creatingCat}>
            <Plus className="h-4 w-4" />
            Add category
          </button>
        </form>

        {catError && (
          <p className="mt-3 text-sm text-rose-600 dark:text-rose-400">{catError}</p>
        )}

        {loadingCats ? (
          <LoadingSpinner label="Loading categories..." />
        ) : (
          <div className="mt-5 flex flex-wrap gap-2.5">
            {categories.map((cat) => (
              <div
                key={cat.id}
                className="flex items-center gap-2 rounded-full border border-slate-200 bg-slate-50 px-3.5 py-1.5 text-sm font-medium text-slate-800 dark:border-slate-700 dark:bg-slate-800/70 dark:text-slate-100"
              >
                <span
                  className="h-2.5 w-2.5 rounded-full"
                  style={{ backgroundColor: cat.color || '#4F46E5' }}
                />
                <span>{cat.name}</span>
                {cat.is_default ? (
                  <Lock className="h-3.5 w-3.5 text-slate-400" title="Default category" />
                ) : (
                  <button
                    type="button"
                    onClick={() => handleDeleteCategory(cat.id)}
                    aria-label={`Delete ${cat.name}`}
                    className="ml-0.5 text-slate-400 transition hover:text-rose-600 dark:hover:text-rose-400"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
