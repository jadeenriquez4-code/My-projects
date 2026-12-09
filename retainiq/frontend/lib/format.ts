export const metrics: Record<string, [string, string, string?]> = {
  customers: ["Active customers", "Clients actifs"],
  mrr: ["Monthly recurring revenue", "Revenu mensuel récurrent", "currency"],
  arr: ["Annual recurring revenue", "Revenu annuel récurrent", "currency"],
  grr: ["Gross revenue retention", "Rétention brute des revenus", "ratio"],
  nrr: ["Net revenue retention", "Rétention nette des revenus", "ratio"],
  churn: ["Customer churn", "Attrition client", "ratio"],
  repeat: ["Repeat-purchase rate", "Taux de réachat", "ratio"],
  risk: ["Revenue at risk", "Revenu à risque", "currency"],
  clv: ["Customer lifetime value", "Valeur vie client", "currency"],
  arpa: ["Revenue per account", "Revenu par compte", "currency"],
  cac: ["Acquisition cost", "Coût d’acquisition", "currency"],
  csat: ["Customer satisfaction", "Satisfaction client"],
  nps: ["Net Promoter Score", "Indice de recommandation"],
  resolution: ["Average resolution time", "Délai de résolution", "hours"],
  completion: ["Onboarding completion", "Intégration terminée", "ratio"],
  ttfv: ["Time to first value", "Délai avant activation", "days"],
};

export function value(number: number | null | undefined, kind?: string, french = false) {
  if (number === null || number === undefined) return "—";
  const locale = french ? "fr-CA" : "en-CA";
  if (kind === "currency") return new Intl.NumberFormat(locale, {style: "currency", currency: "CAD", maximumFractionDigits: 0}).format(number);
  if (kind === "ratio") return new Intl.NumberFormat(locale, {style: "percent", maximumFractionDigits: 1}).format(number);
  return new Intl.NumberFormat(locale, {maximumFractionDigits: 1}).format(number)
    + (kind === "hours" ? " h" : kind === "days" ? (french ? " j" : " d") : "");
}

export function download(name: string, rows: string[][]) {
  const csv = rows.map(row => row.map(cell => '"' + cell.replace(/"/g, '""') + '"').join(",")).join("\n");
  const url = URL.createObjectURL(new Blob([csv], {type: "text/csv"}));
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = name;
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
