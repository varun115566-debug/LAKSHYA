import {
  BarChart3,
  Calendar,
  CheckSquare,
  FileText,
  Grid3X3,
  LayoutDashboard,
  Repeat,
  Settings,
  Sparkles,
  Target,
} from 'lucide-react';

export const NAV_ITEMS = [
  { label: 'Dashboard', to: '/', icon: LayoutDashboard, phase: 1, mobile: true },
  { label: 'Tasks', to: '/tasks', icon: CheckSquare, phase: 2, live: true, mobile: true },
  { label: 'Habits', to: '/habits', icon: Repeat, phase: 4, live: true, mobile: false },
  { label: 'Goals', to: '/goals', icon: Target, phase: 3, live: true, mobile: true },
  { label: 'Life Chart', to: '/life-chart', icon: Grid3X3, phase: 3, live: true, mobile: true },
  { label: 'Analytics', to: '/analytics', icon: BarChart3, phase: 4, live: true, mobile: false },
  { label: 'Notes', to: '/notes', icon: FileText, phase: 4, live: true, mobile: false },
  { label: 'AI Planner', to: '/ai-planner', icon: Sparkles, phase: 5, live: true, mobile: false },
  { label: 'Calendar', to: '/calendar', icon: Calendar, phase: 6, live: true, mobile: false },
  { label: 'Settings', to: '/settings', icon: Settings, phase: 1, mobile: true },
];
