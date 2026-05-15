import { useState } from 'react'
import { Input, Button, Card, Space, Typography } from 'antd'
import { SendOutlined } from '@ant-design/icons'

const { TextArea } = Input
const { Text } = Typography

interface Message {
  role: 'user' | 'assistant'
  content: string
}

function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSend = () => {
    if (!input.trim()) return

    const userMessage: Message = { role: 'user', content: input }
    setMessages((prev) => [...prev, userMessage])
    setInput('')
    setLoading(true)

    setTimeout(() => {
      const assistantMessage: Message = {
        role: 'assistant',
        content: '系统正在搭建中，对话分析功能将在后续版本中实现。',
      }
      setMessages((prev) => [...prev, assistantMessage])
      setLoading(false)
    }, 500)
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      <div style={{ flex: 1, overflowY: 'auto', marginBottom: '16px' }}>
        {messages.length === 0 && (
          <div style={{ textAlign: 'center', padding: '48px 0', color: '#999' }}>
            <Text type="secondary">请输入分析需求，例如：分析那大镇违反群众纪律的案件</Text>
          </div>
        )}
        {messages.map((msg, idx) => (
          <Card
            key={idx}
            size="small"
            style={{
              marginBottom: '8px',
              background: msg.role === 'user' ? '#e6f7ff' : '#f6f6f6',
            }}
          >
            <Text strong>{msg.role === 'user' ? '用户' : '系统'}：</Text>
            <Text>{msg.content}</Text>
          </Card>
        ))}
      </div>
      <Space.Compact style={{ width: '100%' }}>
        <TextArea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="请输入分析需求..."
          autoSize={{ minRows: 1, maxRows: 4 }}
          onPressEnter={(e) => {
            if (!e.shiftKey) {
              e.preventDefault()
              handleSend()
            }
          }}
        />
        <Button
          type="primary"
          icon={<SendOutlined />}
          onClick={handleSend}
          loading={loading}
        >
          发送
        </Button>
      </Space.Compact>
    </div>
  )
}

export default ChatPage
