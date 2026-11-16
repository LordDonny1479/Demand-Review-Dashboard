"use client";

import { useEffect, useMemo, useState } from "react";
import {
  DashboardHeader,
  DataTable,
  StatsBar,
  TableControls,
  quarterForRange,
  selectedPeriodLabel,
} from "./demand-dashboard";

const TABLE_ID = "total-forecast-2027";
const PERIOD_LABELS = {
  base: "Exceedra",
  comparison: "Demand Review",
  base_short: "Exceedra",
  comparison_short: "Demand Review",
  base_stat: "FY 2027 Exceedra Cases",
  comparison_stat: "FY 2027 Demand Review Cases",
  delta: "Delta",
  delta_stat: "FY 2027 Delta Cases",
  pct_stat: "FY 2027 Delta %",
};
const QUARTERS = { all: [0, 11], q1: [0, 2], q2: [3, 5], q3: [6, 8], q4: [9, 11] };

export default function TotalForecastDashboard() {
  const [data, setData] = useState(null);
  const [error, setError] = useState(false);
  const [monthStart, setMonthStart] = useState(0);
  const [monthEnd, setMonthEnd] = useState(11);
  const [quarter, setQuarter] = useState("all");
  const [hideZeros, setHideZeros] = useState(false);
  const [expanded, setExpanded] = useState(() => new Set());

  useEffect(() => {
    const controller = new AbortController();
    fetch("/data/total-forecast-2027.json", { signal: controller.signal })
      .then((response) => {
        if (!response.ok) throw new Error(`Forecast request failed: ${response.status}`);
        return response.json();
      })
      .then((value) => {
        setData(value);
        setExpanded(new Set(value.rows.filter((row) => row.has_children).map((row) => `${TABLE_ID}-${row.row_key}`)));
      })
      .catch((failure) => {
        if (failure.name !== "AbortError") setError(true);
      });
    return () => controller.abort();
  }, []);

  const months = data?.MONTHS || [];
  const visibleMonths = useMemo(() => months.map((label, index) => ({ label, index })).filter((month) => month.index >= monthStart && month.index <= monthEnd), [months, monthStart, monthEnd]);
  const groupKeys = useMemo(() => (data?.rows || []).filter((row) => row.has_children).map((row) => `${TABLE_ID}-${row.row_key}`), [data]);
  const allExpanded = groupKeys.length > 0 && groupKeys.every((key) => expanded.has(key));

  function changeRange(start, end) {
    setMonthStart(start);
    setMonthEnd(end);
    setQuarter(quarterForRange(start, end));
  }

  return (
    <main className="promo-dashboard total-forecast-dashboard">
      <DashboardHeader
        dashboardYear={2027}
        totalForecast
        message="Canada, including Amazon and Costco | Total forecast: baseline and incremental | Displays blended into regular cases | Delta = Demand Review - Exceedra"
      />
      {error ? (
        <section className="tab-pane active" role="alert">Total forecast data could not be loaded.</section>
      ) : !data ? (
        <section className="tab-pane active" role="status">Loading total forecast data...</section>
      ) : (
        <>
          <StatsBar periodLabels={PERIOD_LABELS} stats={data.stats} countLabel="MPGs" />
          <section className="tab-pane active forecast-comparison">
            <div className="forecast-heading">
              <h2>2027 Total Forecast by Product Group / MPG</h2>
              <button className="forecast-command" type="button" onClick={() => setExpanded(allExpanded ? new Set() : new Set(groupKeys))}>
                {allExpanded ? "Collapse all" : "Expand all"}
              </button>
            </div>
            {data.META.unassigned_innovation_count > 0 ? (
              <div className="forecast-coverage" role="note">
                {data.META.unassigned_innovation_count} innovation SKUs have no assigned MPG. Their {Math.round(data.META.unassigned_innovation_cases).toLocaleString("en-US")} FY 2027 cases are included in totals and shown separately.
              </div>
            ) : null}
            {data.META.pending_display_cases > 0 ? (
              <div className="forecast-coverage" role="note">
                {Math.round(data.META.pending_display_cases).toLocaleString("en-US")} FY 2027 Exceedra cases from {data.META.pending_display_count.toLocaleString("en-US")} mixed 12ct/10ct displays await MPG allocation. Included in totals and kept separate.
              </div>
            ) : null}
            <TableControls
              months={months}
              monthStart={monthStart}
              monthEnd={monthEnd}
              quarterSelection={quarter}
              onMonthStartChange={(value) => changeRange(Math.min(Number(value), monthEnd), monthEnd)}
              onMonthEndChange={(value) => changeRange(monthStart, Math.max(Number(value), monthStart))}
              onQuarterChange={(value) => {
                if (QUARTERS[value]) changeRange(...QUARTERS[value]);
                else setQuarter(value);
              }}
              hideZeroChanges={hideZeros}
              onZeroToggle={setHideZeros}
              showProductDrilldown={false}
            />
            <div className="legend" aria-label="Forecast delta legend">
              <span className="li"><span className="sw sw-up" /> Demand Review higher</span>
              <span className="li"><span className="sw sw-dn" /> Demand Review lower</span>
              <span className="legend-note">Exceedra: {data.META.exceedra_as_of} | Demand Review: {data.META.demand_review_as_of}</span>
            </div>
            <DataTable
              expandedGroups={expanded}
              hideZeroChanges={hideZeros}
              labelHeader="Product Group / MPG"
              months={months}
              periodLabels={PERIOD_LABELS}
              rows={data.rows}
              showNewLabel={false}
              summaryLabel={selectedPeriodLabel(months, monthStart, monthEnd, quarter)}
              tabId={TABLE_ID}
              toggleGroup={(key) => setExpanded((current) => {
                const next = new Set(current);
                if (next.has(key)) next.delete(key);
                else next.add(key);
                return next;
              })}
              visibleMonths={visibleMonths}
            />
          </section>
          <footer className="data-footnote">
            Sources: {data.META.exceedra_source}; {data.META.demand_review_source}, Forecast AL:AW. Negative adjustments retained. Totals calculated before whole-case rounding.
          </footer>
        </>
      )}
    </main>
  );
}
