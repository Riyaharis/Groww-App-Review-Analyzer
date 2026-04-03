export default function ActionList({ actions = [] }) {
  if (actions.length === 0) return null

  return (
    <div className="bg-white rounded-2xl border border-gray-100 p-8">
      <h2 className="font-black text-[#0D0D0D] text-sm uppercase tracking-widest mb-5">Action Ideas</h2>
      <ul className="space-y-4">
        {actions.map((action, idx) => (
          <li key={idx} className="flex items-start gap-4">
            <span className="shrink-0 w-7 h-7 rounded-xl bg-[#0D0D0D] text-white flex items-center justify-center text-xs font-black mt-0.5">
              {idx + 1}
            </span>
            <span className="text-sm text-gray-600 font-medium leading-relaxed pt-1">{action}</span>
          </li>
        ))}
      </ul>
    </div>
  )
}
