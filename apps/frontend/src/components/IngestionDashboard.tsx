import { useEffect, useState } from "react";
import {
  BookOpen,
  Cloud,
  Globe,
  Loader2,
  Newspaper,
  Play,
  RefreshCw,
  Rss,
  TrendingUp,
  MessageSquare,
} from "lucide-react";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  BarChart,
  Bar,
} from "recharts";

interface CollectorStatus {
  name: string;
  last_run_at: string | null;
  last_success_at: string | null;
  last_error: string | null;
  records_collected: number;
  is_running: boolean;
}

const COLLECTOR_META: Record<string, { label: string; icon: React.ReactNode }> = {
  google_trends: { label: "Google Trends", icon: <TrendingUp size={16} /> },
  google_news: { label: "Google News", icon: <Globe size={16} /> },
  rss_feeds: { label: "RSS Feeds", icon: <Rss size={16} /> },
  hackernews: { label: "Hacker News", icon: <Newspaper size={16} /> },
  arxiv: { label: "arXiv Papers", icon: <BookOpen size={16} /> },
  stackexchange: { label: "Stack Exchange", icon: <MessageSquare size={16} /> },
  weather: { label: "Weather", icon: <Cloud size={16} /> },
};

// Mock chart data (will be replaced by real API data in Phase 2)
const mockTrendData = [
  { date: "Mon", reddit: 240, trends: 180, weather: 15 },
  { date: "Tue", reddit: 320, trends: 210, weather: 15 },
  { date: "Wed", reddit: 280, trends: 250, weather: 15 },
  { date: "Thu", reddit: 360, trends: 190, weather: 15 },
  { date: "Fri", reddit: 400, trends: 300, weather: 15 },
  { date: "Sat", reddit: 290, trends: 170, weather: 15 },
  { date: "Sun", reddit: 310, trends: 220, weather: 15 },
];

export function IngestionDashboard() {
  const [statuses, setStatuses] = useState<CollectorStatus[]>([]);
  const [loading, setLoading] = useState(true);
  const [triggering, setTriggering] = useState<string | null>(null);

  const fetchStatus = async () => {
    try {
      const res = await fetch("/api/v1/ingestion/status");
      if (res.ok) {
        const data = await res.json();
        setStatuses(data);
      }
    } catch {
      // API not available yet — use empty state
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStatus();
    const interval = setInterval(fetchStatus, 15000); // Poll every 15s
    return () => clearInterval(interval);
  }, []);

  const triggerCollector = async (name: string) => {
    setTriggering(name);
    try {
      await fetch(`/api/v1/ingestion/trigger/${name}`, { method: "POST" });
      setTimeout(fetchStatus, 2000);
    } catch {
      // Handle error
    } finally {
      setTriggering(null);
    }
  };

  const formatDate = (d: string | null) => {
    if (!d) return "Never";
    return new Date(d).toLocaleString();
  };

  return (
    <div className="p-8">
      {/* Header */}
      <div className="mb-8">
        <h2 className="text-2xl font-semibold text-white mb-1">
          Data Ingestion Dashboard
        </h2>
        <p className="text-tf-text-muted">
          Monitor and trigger data collection pipelines across Google Trends,
          Reddit, and weather sources.
        </p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        {Object.entries(COLLECTOR_META).map(([key, meta]) => {
          const status = statuses.find((s) => s.name === key);
          return (
            <div
              key={key}
              className="bg-tf-surface border border-tf-border rounded-xl p-6"
            >
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-lg bg-tf-primary/20 flex items-center justify-center text-tf-primary">
                    {meta.icon}
                  </div>
                  <div>
                    <h3 className="font-medium text-white">{meta.label}</h3>
                    <span className="text-xs text-tf-text-muted">
                      {status?.is_running ? "Running..." : "Idle"}
                    </span>
                  </div>
                </div>
                <span
                  className={`w-2.5 h-2.5 rounded-full ${
                    status?.is_running
                      ? "bg-tf-warning animate-pulse"
                      : status?.last_error
                        ? "bg-tf-danger"
                        : "bg-tf-success"
                  }`}
                />
              </div>

              <div className="space-y-2 mb-4">
                <div className="flex justify-between text-sm">
                  <span className="text-tf-text-muted">Records</span>
                  <span className="text-white font-mono">
                    {status?.records_collected.toLocaleString() ?? 0}
                  </span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-tf-text-muted">Last Run</span>
                  <span className="text-tf-text-muted text-xs">
                    {formatDate(status?.last_run_at ?? null)}
                  </span>
                </div>
                {status?.last_error && (
                  <div className="text-xs text-tf-danger mt-1 truncate">
                    {status.last_error}
                  </div>
                )}
              </div>

              <button
                onClick={() => triggerCollector(key)}
                disabled={triggering === key || status?.is_running}
                className="w-full flex items-center justify-center gap-2 py-2 px-4 rounded-lg bg-tf-primary/20 text-tf-primary hover:bg-tf-primary/30 disabled:opacity-50 disabled:cursor-not-allowed transition-colors text-sm font-medium"
              >
                {triggering === key ? (
                  <Loader2 size={14} className="animate-spin" />
                ) : status?.is_running ? (
                  <RefreshCw size={14} className="animate-spin" />
                ) : (
                  <Play size={14} />
                )}
                {status?.is_running ? "Running..." : "Run Now"}
              </button>
            </div>
          );
        })}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Ingestion Volume over Time */}
        <div className="bg-tf-surface border border-tf-border rounded-xl p-6">
          <h3 className="font-medium text-white mb-4">
            Ingestion Volume (7 days)
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={mockTrendData}>
                <defs>
                  <linearGradient id="colorReddit" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#8b5cf6" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#8b5cf6" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="colorTrends" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#3d3758" />
                <XAxis dataKey="date" stroke="#9489a9" fontSize={12} />
                <YAxis stroke="#9489a9" fontSize={12} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#1e1b2e",
                    border: "1px solid #3d3758",
                    borderRadius: "8px",
                    color: "#e2e0e7",
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="reddit"
                  stroke="#8b5cf6"
                  fill="url(#colorReddit)"
                  strokeWidth={2}
                  name="Reddit Posts"
                />
                <Area
                  type="monotone"
                  dataKey="trends"
                  stroke="#3b82f6"
                  fill="url(#colorTrends)"
                  strokeWidth={2}
                  name="Trend Signals"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Records by Collector */}
        <div className="bg-tf-surface border border-tf-border rounded-xl p-6">
          <h3 className="font-medium text-white mb-4">
            Total Records by Collector
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={statuses.map((s) => ({
                  name: COLLECTOR_META[s.name]?.label ?? s.name,
                  records: s.records_collected,
                }))}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#3d3758" />
                <XAxis dataKey="name" stroke="#9489a9" fontSize={12} />
                <YAxis stroke="#9489a9" fontSize={12} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#1e1b2e",
                    border: "1px solid #3d3758",
                    borderRadius: "8px",
                    color: "#e2e0e7",
                  }}
                />
                <Bar dataKey="records" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Quick Stats */}
      <div className="mt-6 grid grid-cols-2 md:grid-cols-4 gap-4">
        {[
          { label: "Total Records", value: statuses.reduce((a, s) => a + s.records_collected, 0).toLocaleString() },
          { label: "Collectors Active", value: `${statuses.filter((s) => !s.last_error).length}/${statuses.length}` },
          { label: "API Status", value: loading ? "Connecting..." : "Connected" },
          { label: "Next Scheduled Run", value: "3:00 AM UTC" },
        ].map((stat) => (
          <div
            key={stat.label}
            className="bg-tf-surface border border-tf-border rounded-xl p-4"
          >
            <span className="text-xs text-tf-text-muted">{stat.label}</span>
            <p className="text-lg font-semibold text-white mt-1">
              {stat.value}
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}
