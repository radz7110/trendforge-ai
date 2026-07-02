import {
  BarChart3,
  Database,
  LayoutDashboard,
  MessageSquare,
  RotateCcw,
  Shirt,
  TrendingUp,
  Zap,
} from "lucide-react";

type Page =
  | "dashboard"
  | "ingestion"
  | "trends"
  | "forecasting"
  | "returns"
  | "recommendations"
  | "assistant";

interface SidebarProps {
  currentPage: Page;
  onNavigate: (page: Page) => void;
}

const navItems: { id: Page; label: string; icon: React.ReactNode }[] = [
  { id: "dashboard", label: "Dashboard", icon: <LayoutDashboard size={20} /> },
  { id: "ingestion", label: "Data Ingestion", icon: <Database size={20} /> },
  { id: "trends", label: "Trend Prediction", icon: <TrendingUp size={20} /> },
  { id: "forecasting", label: "Demand Forecasting", icon: <BarChart3 size={20} /> },
  { id: "returns", label: "Return Intelligence", icon: <RotateCcw size={20} /> },
  { id: "recommendations", label: "Outfit Recs", icon: <Shirt size={20} /> },
  { id: "assistant", label: "AI Assistant", icon: <MessageSquare size={20} /> },
];

export function Sidebar({ currentPage, onNavigate }: SidebarProps) {
  return (
    <aside className="w-64 bg-tf-surface border-r border-tf-border flex flex-col shrink-0">
      {/* Logo */}
      <div className="p-6 border-b border-tf-border">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-tf-primary to-tf-accent flex items-center justify-center">
            <Zap size={16} className="text-white" />
          </div>
          <div>
            <h1 className="text-lg font-bold text-white leading-tight">
              TrendForge
            </h1>
            <span className="text-xs text-tf-text-muted">Fashion Intelligence</span>
          </div>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 p-4 space-y-1 overflow-auto">
        {navItems.map((item) => (
          <button
            key={item.id}
            onClick={() => onNavigate(item.id)}
            className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
              currentPage === item.id
                ? "bg-tf-primary/20 text-tf-primary"
                : "text-tf-text-muted hover:text-white hover:bg-tf-surface-light"
            }`}
          >
            {item.icon}
            {item.label}
          </button>
        ))}
      </nav>

      {/* Footer */}
      <div className="p-4 border-t border-tf-border">
        <div className="flex items-center gap-2 px-2">
          <div className="w-2 h-2 rounded-full bg-tf-success animate-pulse" />
          <span className="text-xs text-tf-text-muted">System Online</span>
        </div>
      </div>
    </aside>
  );
}
