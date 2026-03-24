interface Props {
  processName: string
  nodeCount: number
  edgeCount: number
  generatedAt: string
}

export default function ProcessHeader({ processName, nodeCount, edgeCount, generatedAt }: Props) {
  return (
    <div className="flex items-center justify-between mb-4">
      <div>
        <h1 className="text-2xl font-bold text-text-primary">{processName}</h1>
        <p className="text-sm text-text-muted">
          {nodeCount} nodes &middot; {edgeCount} edges &middot; Generated {new Date(generatedAt).toLocaleString()}
        </p>
      </div>
    </div>
  )
}
