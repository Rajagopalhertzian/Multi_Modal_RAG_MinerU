import { useState } from 'react';
import { Outlet, NavLink, useLocation } from 'react-router-dom';
import { Menu, X, ChevronLeft, LogOut, Settings, BookOpen, MessageSquare, BarChart2 } from 'lucide-react';
import { Button } from './common/Button';
import { cn } from '../utils/format';
import { useAuthStore } from '../stores/authStore';
import { EvidencePanel } from './Evidence/EvidencePanel';

export function Layout() {
  const location = useLocation();
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const { user, logout } = useAuthStore();

  const navigation = [
    { name: 'Library', href: '/library', icon: BookOpen },
    { name: 'Chat', href: '/chat', icon: MessageSquare },
    { name: 'Analytics', href: '/analytics', icon: BarChart2 },
    { name: 'Settings', href: '/settings', icon: Settings },
  ];

  const handleLogout = () => {
    logout();
  };

  return (
    <div className="min-h-screen bg-surface-50 flex">
      <button
        className="lg:hidden fixed top-4 left-4 z-50 btn-secondary"
        onClick={() => setMobileMenuOpen(true)}
        aria-label="Open menu"
      >
        <Menu className="h-5 w-5" />
      </button>

      <aside
        className={cn(
          'fixed lg:static inset-y-0 left-0 z-40 bg-white border-r border-surface-200 transition-all duration-300 flex flex-col',
          sidebarOpen ? 'w-64' : 'w-20',
          mobileMenuOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        )}
      >
        <div className="flex items-center justify-between h-16 px-4 border-b border-surface-200">
          <span className={cn('font-bold text-lg text-surface-900 transition-opacity', sidebarOpen ? 'opacity-100' : 'opacity-0')}>
            Folio
          </span>
          <button
            className="lg:hidden btn-ghost p-1"
            onClick={() => setMobileMenuOpen(false)}
            aria-label="Close menu"
          >
            <X className="h-5 w-5" />
          </button>
          <button
            className={cn('lg:flex hidden btn-ghost p-1', sidebarOpen ? 'ml-auto' : 'mx-auto')}
            onClick={() => setSidebarOpen(!sidebarOpen)}
            aria-label={sidebarOpen ? 'Collapse sidebar' : 'Expand sidebar'}
          >
            {sidebarOpen ? <ChevronLeft className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>

        <nav className="flex-1 p-4 space-y-1 overflow-y-auto" role="navigation" aria-label="Main navigation">
          {navigation.map((item) => {
            const Icon = item.icon;
            const isActive = location.pathname === item.href || (item.href !== '/library' && location.pathname.startsWith(item.href));
            return (
              <NavLink
                key={item.name}
                to={item.href}
                className={cn(
                  'flex items-center gap-3 px-3 py-2.5 rounded-lg transition-colors',
                  isActive
                    ? 'bg-primary-50 text-primary-700'
                    : 'text-surface-600 hover:bg-surface-100 hover:text-surface-900'
                )}
                aria-current={isActive ? 'page' : undefined}
              >
                <Icon className="h-5 w-5 flex-shrink-0" aria-hidden="true" />
                <span className={cn('font-medium transition-opacity', sidebarOpen ? 'opacity-100' : 'opacity-0')}>
                  {item.name}
                </span>
              </NavLink>
            );
          })}
        </nav>

        <div className="p-4 border-t border-surface-200">
          <div className="flex items-center gap-3 px-3 py-2">
            <div className="w-8 h-8 rounded-full bg-primary-100 flex items-center justify-center flex-shrink-0">
              <span className="text-sm font-medium text-primary-700">
                {user?.name?.charAt(0).toUpperCase() || 'U'}
              </span>
            </div>
            <div className={cn('flex-1 min-w-0 transition-opacity', sidebarOpen ? 'opacity-100' : 'opacity-0')}>
              <p className="text-sm font-medium text-surface-900 truncate">{user?.name || 'User'}</p>
              <p className="text-xs text-surface-500 truncate">{user?.email || 'user@example.com'}</p>
            </div>
          </div>
          <Button
            variant="ghost"
            className="w-full mt-2 justify-start gap-3"
            onClick={handleLogout}
          >
            <LogOut className="h-5 w-5 flex-shrink-0" />
            <span className={cn('transition-opacity', sidebarOpen ? 'opacity-100' : 'opacity-0')}>
              Sign Out
            </span>
          </Button>
        </div>
      </aside>

      {mobileMenuOpen && (
        <div
          className="fixed inset-0 bg-black/50 z-30 lg:hidden"
          onClick={() => setMobileMenuOpen(false)}
          aria-hidden="true"
        />
      )}

      <div className="flex-1 flex flex-col min-w-0 lg:ml-0">
        <header className="sticky top-0 z-20 bg-white border-b border-surface-200">
          <div className="flex items-center justify-between h-16 px-4 sm:px-6">
            <h1 className="text-xl font-semibold text-surface-900">
              {navigation.find((n) => location.pathname === n.href || location.pathname.startsWith(n.href))?.name || 'Folio'}
            </h1>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 overflow-auto">
          <Outlet />
        </main>
      </div>

      <EvidencePanel
        isOpen={false}
        onClose={() => {}}
        citations={[]}
      />
    </div>
  );
}