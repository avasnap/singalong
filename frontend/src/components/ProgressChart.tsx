import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import type { ProgressEntry } from "../types";

interface Props {
  data: ProgressEntry[];
}

export function ProgressChart({ data }: Props) {
  const chartData = data.map((entry, i) => ({
    session: i + 1,
    score: entry.score_percent,
    deviation: entry.avg_cent_deviation,
    date: new Date(entry.created_at).toLocaleDateString(),
  }));

  if (chartData.length === 0) {
    return <p className="empty-state">No practice sessions yet.</p>;
  }

  return (
    <div className="progress-chart">
      <h3>Pitch Accuracy Over Time</h3>
      <ResponsiveContainer width="100%" height={300}>
        <LineChart data={chartData}>
          <CartesianGrid strokeDasharray="3 3" stroke="#333" />
          <XAxis dataKey="session" label={{ value: "Session", position: "bottom" }} />
          <YAxis domain={[0, 100]} label={{ value: "Score %", angle: -90, position: "insideLeft" }} />
          <Tooltip
            contentStyle={{ backgroundColor: "#1a1a2e", border: "1px solid #333" }}
            labelFormatter={(v) => `Session ${v}`}
            formatter={(value: number, name: string) => [
              name === "score" ? `${value.toFixed(1)}%` : `${value.toFixed(0)} cents`,
              name === "score" ? "Score" : "Avg Deviation",
            ]}
          />
          <Line type="monotone" dataKey="score" stroke="#4a9eff" strokeWidth={2} dot />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
