interface Props {
  scorePercent: number | null;
  avgCentDeviation: number | null;
  medianCentDeviation: number | null;
}

export function ScoreCard({ scorePercent, avgCentDeviation, medianCentDeviation }: Props) {
  if (scorePercent === null) return null;

  const grade =
    scorePercent >= 90 ? "A" :
    scorePercent >= 75 ? "B" :
    scorePercent >= 60 ? "C" :
    scorePercent >= 40 ? "D" : "F";

  const gradeColor =
    grade === "A" ? "#4caf50" :
    grade === "B" ? "#8bc34a" :
    grade === "C" ? "#ffc107" :
    grade === "D" ? "#ff9800" : "#f44336";

  return (
    <div className="score-card">
      <div className="score-grade" style={{ color: gradeColor }}>
        {grade}
      </div>
      <div className="score-details">
        <div className="score-main">
          <span className="score-value">{scorePercent.toFixed(1)}%</span>
          <span className="score-label">notes in tune</span>
        </div>
        <div className="score-metrics">
          <div>
            <span className="metric-value">{avgCentDeviation?.toFixed(0)}</span>
            <span className="metric-label">avg cents off</span>
          </div>
          <div>
            <span className="metric-value">{medianCentDeviation?.toFixed(0)}</span>
            <span className="metric-label">median cents off</span>
          </div>
        </div>
      </div>
    </div>
  );
}
