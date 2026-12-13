export function FormulaCard({ step }) {
  return (
    <div className="rounded-xl border border-slate-200 dark:border-navy-700 bg-white dark:bg-navy-900/90 p-4 space-y-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h4 className="text-sm font-semibold text-slate-900 dark:text-cyan-300">{step.name}</h4>
        <span className="px-2.5 py-1 rounded-md text-xs font-mono font-semibold bg-cyan-500/15 text-cyan-600 dark:text-cyan-300 border border-cyan-500/30">
          {step.symbol} = {step.result} {step.unit}
        </span>
      </div>
      <div className="p-2.5 rounded-lg bg-slate-100 dark:bg-navy-950 font-mono text-xs text-slate-800 dark:text-slate-200 overflow-x-auto">
        <div>
          <span className="text-slate-500 dark:text-slate-400">Formula: </span>
          {step.formula}
        </div>
        <div className="mt-1">
          <span className="text-slate-500 dark:text-slate-400">Substituted: </span>
          {step.substituted}
        </div>
      </div>
      <div className="flex flex-wrap gap-2">
        {step.variables.map((v) => (
          <span
            key={v.symbol}
            className="text-[11px] px-2 py-0.5 rounded bg-slate-100 dark:bg-navy-800 text-slate-700 dark:text-slate-300 border border-slate-200 dark:border-navy-700"
            title={v.description}
          >
            <span className="font-mono font-semibold">{v.symbol}</span> ({v.description}) = {v.value} {v.unit}
          </span>
        ))}
      </div>
      <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">{step.interpretation}</p>
    </div>
  );
}
