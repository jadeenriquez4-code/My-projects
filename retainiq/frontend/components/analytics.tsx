"use client";

import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Card } from "./ui/card";
import { metrics, value } from "@/lib/format";
import type { Overview, Trend } from "@/lib/types";

export function Metric({id, amount, definition, french}: {id: string; amount: number | null; definition: string; french: boolean}) {
  const [en, fr, kind] = metrics[id];
  return <Card className="metric" title={definition}><p>{french ? fr : en}</p><strong>{value(amount, kind, french)}</strong></Card>;
}

export function RevenueChart({data, french}: {data: Trend[]; french: boolean}) {
  return <Card className="chart">
    <header><div><h2>{french ? "Évolution des revenus" : "Revenue over time"}</h2>
      <p>{french ? "Abonnements et transactions en CAD" : "Subscriptions and marketplace transactions · CAD"}</p></div>
      <span className="tag">CAD</span></header>
    <div className="chart-area" role="img" aria-label={french ? "Graphique des revenus" : "Revenue trend chart"}>
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{top: 10, right: 14, left: 0, bottom: 0}}>
          <defs><linearGradient id="mrr-fill" x1="0" x2="0" y1="0" y2="1">
            <stop offset="0%" stopColor="#3b77ff" stopOpacity={0.3}/><stop offset="100%" stopColor="#3b77ff" stopOpacity={0.02}/>
          </linearGradient></defs>
          <CartesianGrid stroke="var(--line)" vertical={false} strokeDasharray="4 4" />
          <XAxis dataKey="month" tickFormatter={month => new Intl.DateTimeFormat(french ? "fr-CA" : "en", {month: "short", timeZone: "UTC"}).format(new Date(month + "-01"))}
            stroke="var(--muted)" axisLine={false} tickLine={false} fontSize={12} />
          <YAxis tickFormatter={n => `$${Math.round(n / 1000)}k`} width={52} stroke="var(--muted)" axisLine={false} tickLine={false} fontSize={12} />
          <Tooltip formatter={n => value(Number(n), "currency", french)} contentStyle={{background: "var(--surface)", borderColor: "var(--line)", borderRadius: 8}} />
          <Area name="MRR" dataKey="mrr" stroke="#386bf2" fill="url(#mrr-fill)" strokeWidth={2.5} type="monotone" isAnimationActive={false}/>
          <Area name={french ? "Transactions" : "Marketplace"} dataKey="transactions" stroke="#119b89" fill="transparent" strokeWidth={2} type="monotone" isAnimationActive={false}/>
        </AreaChart>
      </ResponsiveContainer>
    </div>
    <div className="legend"><span><i/> {french ? "Abonnements" : "Subscription MRR"}</span><span><i/> {french ? "Transactions" : "Marketplace transactions"}</span></div>
  </Card>;
}

export function HealthDistribution({data, french}: {data: Record<string, number>; french: boolean}) {
  const groups = [["Healthy", "Sain", "#1a9a80"], ["Watch", "À surveiller", "#d5992e"], ["At risk", "À risque", "#e16275"]];
  const total = Object.values(data).reduce((a, b) => a + b, 0);
  return <Card><header><div><h2>{french ? "Santé du portefeuille" : "Portfolio health"}</h2>
    <p>{french ? "Comptes actifs par groupe" : "Active accounts by health band"}</p></div></header>
    {total ? <>
      <div className="distribution" aria-hidden="true">{groups.map(([name,, color]) => <i key={name} style={{flex: data[name] || 0, background: color}} />)}</div>
      <ul className="clean">{groups.map(([name, fr, color]) => <li key={name}><span><i style={{background: color}}/>{french ? fr : name}</span><strong>{data[name] ?? 0}</strong></li>)}</ul>
    </> : <p>{french ? "Disponible pour le dernier mois." : "Available for the latest snapshot."}</p>}
  </Card>;
}

export function Cohorts({data, french}: {data: Overview; french: boolean}) {
  const months = data.trend.map(row => row.month);
  const periods = [...new Set(data.cohorts.map(row => row.cohort))];
  const rates = new Map(data.cohorts.map(row => [row.cohort + row.month, row.rate]));
  return <Card><h2>{french ? "Rétention par cohorte" : "Cohort retention"}</h2><p>{french ? "Comptes actifs par mois d’acquisition" : "Percent active by acquisition month"}</p>
    <div className="table-scroll"><table><thead><tr><th>{french ? "Cohorte" : "Cohort"}</th>{months.map(month => <th key={month}>{month.slice(5)}</th>)}</tr></thead>
      <tbody>{periods.map(period => <tr key={period}><th scope="row">{period}</th>{months.map(month => {
        const rate = rates.get(period + month);
        return <td className="heat" key={month} style={rate === undefined ? {} : {background: `rgba(56,107,242,${.07 + .43 * rate})`}}>{value(rate, "ratio", french)}</td>;
      })}</tr>)}</tbody></table></div>
  </Card>;
}
