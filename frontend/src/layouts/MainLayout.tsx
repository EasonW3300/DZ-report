import { Outlet } from 'react-router-dom'
import { Layout, Menu } from 'antd'
import { MessageOutlined } from '@ant-design/icons'

const { Header, Sider, Content } = Layout

const menuItems = [
  {
    key: '/chat',
    icon: <MessageOutlined />,
    label: '对话分析',
  },
]

function MainLayout() {
  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider theme="light" width={200}>
        <div style={{ padding: '16px', fontSize: '16px', fontWeight: 'bold', textAlign: 'center' }}>
          案件智能分析平台
        </div>
        <Menu
          mode="inline"
          items={menuItems}
          defaultSelectedKeys={['/chat']}
          style={{ borderRight: 0 }}
        />
      </Sider>
      <Layout>
        <Header style={{ background: '#fff', padding: '0 24px', borderBottom: '1px solid #f0f0f0' }}>
          <h2 style={{ margin: 0, lineHeight: '64px' }}>纪委案件智能分析报告平台</h2>
        </Header>
        <Content style={{ margin: '24px', padding: '24px', background: '#fff', borderRadius: '8px' }}>
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  )
}

export default MainLayout
