import {
  BarChart3,
  FlaskConical,
  MessageSquare,
  RotateCcw,
  Shirt,
  TrendingUp,
} from "lucide-react";

interface PlaceholderPageProps {
  title: string;
  description: string;
  icon: string;
}

const iconMap: Record<string, React.ReactNode> = {
  TrendingUp: <TrendingUp size={40} />,
  BarChart3: <BarChart3 size={40} />,
  RotateCcw: <RotateCcw size={40} />,
  Shirt: <Shirt size={40} />,
  MessageSquare: <MessageSquare size={40} />,
};

export function PlaceholderPage({ title, description, icon }: PlaceholderPageProps) {
  return (
    <div className="p-8 flex items-center justify-center min-h-full">
      <div className="text-center max-w-md">
        <div className="w-20 h-20 rounded-2xl bg-tf-primary/20 flex items-center justify-center text-tf-primary mx-auto mb-6">
          {iconMap[icon] ?? <FlaskConical size={40} />}
        </div>
        <h2 className="text-2xl font-semibold text-white mb-3">{title}</h2>
        <p className="text-tf-text-muted mb-6">{description}</p>
        <div className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-tf-surface-light border border-tf-border text-sm text-tf-text-muted">
          <FlaskConical size={14} />
          Coming in Phase 2
        </div>
      </div>
    </div>
  );
}
