import { useState } from "react";
import { Sidebar } from "./components/Sidebar";
import { IngestionDashboard } from "./components/IngestionDashboard";
import { PlaceholderPage } from "./components/PlaceholderPage";

type Page =
  | "dashboard"
  | "ingestion"
  | "trends"
  | "forecasting"
  | "returns"
  | "recommendations"
  | "assistant";

function App() {
  const [currentPage, setCurrentPage] = useState<Page>("dashboard");

  const renderPage = () => {
    switch (currentPage) {
      case "dashboard":
        return <IngestionDashboard />;
      case "ingestion":
        return <IngestionDashboard />;
      case "trends":
        return (
          <PlaceholderPage
            title="Trend Prediction Engine"
            description="Analyze social media, search trends, and customer sentiment to identify emerging fashion trends."
            icon="TrendingUp"
          />
        );
      case "forecasting":
        return (
          <PlaceholderPage
            title="Demand Forecasting Engine"
            description="Predict future demand using historical sales, seasonality, promotions, and external signals."
            icon="BarChart3"
          />
        );
      case "returns":
        return (
          <PlaceholderPage
            title="Return Intelligence Engine"
            description="Predict return likelihood, identify fraud, and uncover product quality issues."
            icon="RotateCcw"
          />
        );
      case "recommendations":
        return (
          <PlaceholderPage
            title="Outfit Recommendation Engine"
            description="Computer vision-powered visual similarity search and outfit completion."
            icon="Shirt"
          />
        );
      case "assistant":
        return (
          <PlaceholderPage
            title="LLM Fashion Assistant"
            description="Natural language interface for complex business questions powered by RAG."
            icon="MessageSquare"
          />
        );
      default:
        return <IngestionDashboard />;
    }
  };

  return (
    <div className="flex h-screen bg-tf-bg">
      <Sidebar currentPage={currentPage} onNavigate={setCurrentPage} />
      <main className="flex-1 overflow-auto">{renderPage()}</main>
    </div>
  );
}

export default App;
