import { useState } from 'react';
import { User, Bell, Shield, Palette, Database, Save, Loader2 } from 'lucide-react';
import { Button } from '../components/common/Button';
import { Input } from '../components/common/Input';
import { cn } from '../utils/format';
import { useAuthStore } from '../stores/authStore';

export function Settings() {
  const { user } = useAuthStore();
  const [activeTab, setActiveTab] = useState('profile');
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  const tabs = [
    { id: 'profile', label: 'Profile', icon: User },
    { id: 'notifications', label: 'Notifications', icon: Bell },
    { id: 'security', label: 'Security', icon: Shield },
    { id: 'appearance', label: 'Appearance', icon: Palette },
    { id: 'data', label: 'Data', icon: Database },
  ];

  const handleSave = async () => {
    setSaving(true);
    await new Promise((resolve) => setTimeout(resolve, 1000));
    setSaving(false);
    setSaved(true);
    setTimeout(() => setSaved(false), 3000);
  };

  return (
    <div className="max-w-4xl mx-auto">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-surface-900">Settings</h1>
        <p className="text-surface-500 mt-1">Manage your account and preferences</p>
      </div>

      <div className="card">
        <div className="border-b border-surface-200 overflow-x-auto">
          <nav className="flex min-w-max" role="tablist">
            {tabs.map((tab) => {
              const Icon = tab.icon;
              return (
                <button
                  key={tab.id}
                  role="tab"
                  aria-selected={activeTab === tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={cn(
                    'px-6 py-4 text-sm font-medium border-b-2 transition-colors whitespace-nowrap',
                    activeTab === tab.id
                      ? 'border-primary-500 text-primary-600'
                      : 'border-transparent text-surface-500 hover:text-surface-700 hover:border-surface-300'
                  )}
                >
                  <Icon className="h-5 w-5 inline-block mr-2" aria-hidden="true" />
                  {tab.label}
                </button>
              );
            })}
          </nav>
        </div>

        <div className="p-6">
          {activeTab === 'profile' && <ProfileSettings user={user} />}
          {activeTab === 'notifications' && <NotificationSettings />}
          {activeTab === 'security' && <SecuritySettings />}
          {activeTab === 'appearance' && <AppearanceSettings />}
          {activeTab === 'data' && <DataSettings />}

          <div className="mt-6 flex justify-end gap-3 pt-6 border-t border-surface-200">
            <Button variant="secondary" onClick={handleSave} disabled={saving}>
              {saving ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Saving...
                </>
              ) : (
                <>
                  <Save className="h-4 w-4" />
                  Save Changes
                </>
              )}
            </Button>
          </div>
        </div>
      </div>

      {saved && (
        <div className="fixed bottom-4 right-4 bg-green-500 text-white px-4 py-2 rounded-lg shadow-lg animate-slide-in">
          Settings saved successfully!
        </div>
      )}
    </div>
  );
}

function ProfileSettings({ user }: { user: any }) {
  return (
    <div className="space-y-6">
      <div className="flex items-center gap-4">
        <div className="w-20 h-20 rounded-full bg-primary-100 flex items-center justify-center">
          <span className="text-2xl font-bold text-primary-700">
            {user?.name?.charAt(0).toUpperCase() || 'U'}
          </span>
        </div>
        <div>
          <h3 className="text-lg font-medium text-surface-900">{user?.name || 'User'}</h3>
          <p className="text-surface-500">{user?.email || 'user@example.com'}</p>
        </div>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <Input label="Full Name" defaultValue={user?.name || ''} />
        <Input label="Email" type="email" defaultValue={user?.email || ''} />
      </div>
    </div>
  );
}

function NotificationSettings() {
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <p className="font-medium text-surface-900">Email Notifications</p>
          <p className="text-sm text-surface-500">Receive email updates about your documents</p>
        </div>
        <label className="relative inline-flex items-center cursor-pointer">
          <input type="checkbox" defaultChecked className="sr-only peer" />
          <div className="w-11 h-6 bg-surface-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-primary-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-primary-600"></div>
        </label>
      </div>
      <div className="flex items-center justify-between">
        <div>
          <p className="font-medium text-surface-900">Processing Complete</p>
          <p className="text-sm text-surface-500">Notify when document processing finishes</p>
        </div>
        <label className="relative inline-flex items-center cursor-pointer">
          <input type="checkbox" defaultChecked className="sr-only peer" />
          <div className="w-11 h-6 bg-surface-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-primary-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-primary-600"></div>
        </label>
      </div>
      <div className="flex items-center justify-between">
        <div>
          <p className="font-medium text-surface-900">Chat Mentions</p>
          <p className="text-sm text-surface-500">Notify when mentioned in shared conversations</p>
        </div>
        <label className="relative inline-flex items-center cursor-pointer">
          <input type="checkbox" className="sr-only peer" />
          <div className="w-11 h-6 bg-surface-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-primary-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-primary-600"></div>
        </label>
      </div>
    </div>
  );
}

function SecuritySettings() {
  return (
    <div className="space-y-6">
      <div>
        <h3 className="text-lg font-medium text-surface-900 mb-4">Change Password</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <Input label="Current Password" type="password" />
          <Input label="New Password" type="password" />
          <Input label="Confirm New Password" type="password" />
        </div>
      </div>
      <div className="pt-6 border-t border-surface-200">
        <h3 className="text-lg font-medium text-surface-900 mb-4">Two-Factor Authentication</h3>
        <p className="text-surface-500 mb-4">Add an extra layer of security to your account</p>
        <Button variant="secondary">Enable 2FA</Button>
      </div>
      <div className="pt-6 border-t border-surface-200">
        <h3 className="text-lg font-medium text-surface-900 mb-4">Active Sessions</h3>
        <div className="space-y-2">
          <div className="flex items-center justify-between p-3 bg-surface-50 rounded-lg">
            <div>
              <p className="font-medium text-surface-900">Current Session</p>
              <p className="text-sm text-surface-500">Chrome on Windows • Active now</p>
            </div>
            <span className="badge badge-success">Current</span>
          </div>
        </div>
        <Button variant="ghost" className="mt-4 text-red-600 hover:bg-red-50">
          Sign out of all other sessions
        </Button>
      </div>
    </div>
  );
}

function AppearanceSettings() {
  const [theme, setTheme] = useState<'light' | 'dark' | 'system'>('system');
  const [density, setDensity] = useState<'comfortable' | 'compact'>('comfortable');

  return (
    <div className="space-y-6">
      <div>
        <h3 className="text-lg font-medium text-surface-900 mb-4">Theme</h3>
        <div className="grid grid-cols-3 gap-4">
          {(['light', 'dark', 'system'] as const).map((t) => (
            <button
              key={t}
              onClick={() => setTheme(t)}
              className={cn(
                'p-4 rounded-lg border-2 transition-colors text-left',
                theme === t
                  ? 'border-primary-500 bg-primary-50'
                  : 'border-surface-200 hover:border-surface-300'
              )}
            >
              <p className="font-medium capitalize">{t}</p>
            </button>
          ))}
        </div>
      </div>
      <div className="pt-6 border-t border-surface-200">
        <h3 className="text-lg font-medium text-surface-900 mb-4">Density</h3>
        <div className="grid grid-cols-2 gap-4">
          {(['comfortable', 'compact'] as const).map((d) => (
            <button
              key={d}
              onClick={() => setDensity(d)}
              className={cn(
                'p-4 rounded-lg border-2 transition-colors text-left',
                density === d
                  ? 'border-primary-500 bg-primary-50'
                  : 'border-surface-200 hover:border-surface-300'
              )}
            >
              <p className="font-medium capitalize">{d}</p>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}

function DataSettings() {
  return (
    <div className="space-y-6">
      <div>
        <h3 className="text-lg font-medium text-surface-900 mb-4">Export Data</h3>
        <p className="text-surface-500 mb-4">Download a copy of your data</p>
        <Button variant="secondary">Export Data</Button>
      </div>
      <div className="pt-6 border-t border-surface-200">
        <h3 className="text-lg font-medium text-surface-900 mb-4">Delete Account</h3>
        <p className="text-surface-500 mb-4">Permanently delete your account and all data</p>
        <Button variant="danger">Delete Account</Button>
      </div>
    </div>
  );
}