import type { Message } from '../types'
import { format } from 'date-fns'

interface Props {
  message: Message
}

function formatText(text: string): string {
  return text
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/\n/g, '<br/>')
}

export default function MessageBubble({ message }: Props) {
  const isUser = message.role === 'user'
  const time = message.timestamp ? format(new Date(message.timestamp), 'h:mm a') : ''

  return (
    <div className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}>
      <div className="max-w-[80%]">
        <div className="flex items-end gap-2.5">
          {!isUser && (
            <div className="w-8 h-8 rounded-full bg-primary/20 flex items-center justify-center text-xs font-bold text-primary flex-shrink-0">
              AI
            </div>
          )}
          <div className={`px-4 py-3 rounded-2xl ${
            isUser
              ? 'bg-[#4f46e5] text-white rounded-br-md'
              : 'bg-surface-elevated text-text-secondary border border-border rounded-bl-md'
          }`}>
            <div dangerouslySetInnerHTML={{ __html: formatText(message.content) }} className="text-sm leading-relaxed" />
          </div>
        </div>
        <p className={`text-xs text-text-muted mt-1.5 ${isUser ? 'text-right' : 'text-left ml-10'}`}>
          {time}
        </p>
      </div>
    </div>
  )
}
