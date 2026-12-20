
import {
  Chart as ChartJS,
  ArcElement,
  Tooltip,
  Legend,
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
} from "chart.js";

import { Doughnut, Bar } from "react-chartjs-2";

ChartJS.register(
  ArcElement,
  Tooltip,
  Legend,
  CategoryScale,
  LinearScale,
  BarElement,
  Title
);

function Analytics({ incidents = [] }) {
  // ========================================
  // KPI CALCULATIONS
  // ========================================

  const totalIncidents = incidents.length;

  const resolvedIncidents = incidents.filter(
    (item) =>
      item.is_resolved === true ||
      String(item.status || "").toLowerCase() === "resolved"
  ).length;

  const pendingIncidents = incidents.filter(
    (item) =>
      !item.is_resolved &&
      !["resolved", "rejected"].includes(
        String(item.status || "").toLowerCase()
      )
  ).length;

  const resolutionRate =
    totalIncidents === 0
      ? 0
      : Math.round((resolvedIncidents / totalIncidents) * 100);

  // ========================================
  // SEVERITY DISTRIBUTION
  // ========================================

  const severityLabels = ["Low", "Medium", "High", "Critical"];

  const severityCounts = severityLabels.map((severity) =>
    incidents.filter(
      (item) =>
        String(item.severity || "").toLowerCase() ===
        severity.toLowerCase()
    ).length
  );

  const severityData = {
    labels: severityLabels,
    datasets: [
      {
        data: severityCounts,
        backgroundColor: [
          "#10b981",
          "#f59e0b",
          "#ef4444",
          "#7f1d1d",
        ],
        borderWidth: 0,
        hoverOffset: 7,
      },
    ],
  };

  // ========================================
  // INCIDENT STATUS
  // ========================================

  const statusLabels = [
    "Awaiting Verification",
    "Verified",
    "Complaint Drafted",
    "Submitted",
    "In Progress",
    "Resolved",
    "Escalated",
    "Rejected",
  ];

  const statusCounts = statusLabels.map((status) =>
    incidents.filter(
      (item) =>
        String(item.status || "").toLowerCase() ===
        status.toLowerCase()
    ).length
  );

  const statusData = {
    labels: statusLabels,
    datasets: [
      {
        label: "Number of Incidents",
        data: statusCounts,
        backgroundColor: "#3b82f6",
        borderRadius: 6,
        barThickness: 22,
      },
    ],
  };

  // ========================================
  // HAZARD TYPE DISTRIBUTION
  // ========================================

  const hazardCounts = incidents.reduce((result, item) => {
    const hazard = item.hazard_type || "Other";

    result[hazard] = (result[hazard] || 0) + 1;

    return result;
  }, {});

  const hazardLabels = Object.keys(hazardCounts);

  const hazardData = {
    labels: hazardLabels,
    datasets: [
      {
        label: "Reported Hazards",
        data: Object.values(hazardCounts),
        backgroundColor: "#8b5cf6",
        borderRadius: 6,
        barThickness: 24,
      },
    ],
  };

  // ========================================
  // CHART OPTIONS
  // ========================================

  const doughnutOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: "bottom",
        labels: {
          usePointStyle: true,
          padding: 18,
          font: { size: 11 },
        },
      },
    },
  };

  const barOptions = {
    responsive: true,
    maintainAspectRatio: false,
    indexAxis: "y",
    plugins: {
      legend: { display: false },
    },
    scales: {
      x: {
        beginAtZero: true,
        ticks: {
          precision: 0,
          stepSize: 1,
        },
      },
      y: {
        grid: { display: false },
      },
    },
  };

  // ========================================
  // DASHBOARD UI
  // ========================================

  return (
    <section className="analytics-section">

      <div className="analytics-heading">
        <div>
          <h2>Road Safety Analytics</h2>
          <p>
            Overall performance and road incident statistics
          </p>
        </div>

        <span className="live-tag">
          ● Live backend data
        </span>
      </div>

      

      {/* CHARTS */}

      <div className="analytics-grid">

        <div className="panel chart-panel">
          <h3>Severity Distribution</h3>
          <p>Incidents grouped by severity level</p>

          <div className="chart-container doughnut-container">
            {incidents.length === 0 ? (
              <div className="chart-empty">
                No incident data available
              </div>
            ) : (
              <Doughnut
                data={severityData}
                options={doughnutOptions}
              />
            )}
          </div>
        </div>

        <div className="panel chart-panel">
          <h3>Incident Status</h3>
          <p>Current progress of reported incidents</p>

          <div className="chart-container bar-container">
            {incidents.length === 0 ? (
              <div className="chart-empty">
                No incident data available
              </div>
            ) : (
              <Bar
                data={statusData}
                options={barOptions}
              />
            )}
          </div>
        </div>

        <div className="panel chart-panel">
          <h3>Hazard Type Analysis</h3>
          <p>Distribution of different road hazards</p>

          <div className="chart-container bar-container">
            {incidents.length === 0 ? (
              <div className="chart-empty">
                No incident data available
              </div>
            ) : (
              <Bar
                data={hazardData}
                options={barOptions}
              />
            )}
          </div>
        </div>

      </div>

    </section>
  );
}

export default Analytics;
