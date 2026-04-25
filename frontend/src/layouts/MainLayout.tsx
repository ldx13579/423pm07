import React from 'react';
import { Layout, Menu, Avatar, Dropdown, Button } from 'antd';
import {
  HomeOutlined,
  UserOutlined,
  CalendarOutlined,
  FileTextOutlined,
  DashboardOutlined,
  QrcodeOutlined,
  LogoutOutlined,
  QuestionCircleOutlined,
  ClockCircleOutlined,
  MedicineBoxOutlined,
  ImportOutlined
} from '@ant-design/icons';
import { useNavigate, useLocation } from 'react-router-dom';
import type { MenuProps } from 'antd';

import { User } from '../types';

const { Header, Sider, Content } = Layout;

interface MainLayoutProps {
  user: User;
  onLogout: () => void;
  children: React.ReactNode;
}

const MainLayout: React.FC<MainLayoutProps> = ({ user, onLogout, children }) => {
  const navigate = useNavigate();
  const location = useLocation();

  const getMenuItems = (): MenuProps['items'] => {
    const baseItems: MenuProps['items'] = [
      {
        key: '/',
        icon: <HomeOutlined />,
        label: '首页',
        onClick: () => navigate('/'),
      },
      {
        key: '/archives',
        icon: <UserOutlined />,
        label: '接种档案',
        onClick: () => navigate('/archives'),
      },
      {
        key: '/appointment',
        icon: <CalendarOutlined />,
        label: '预约接种',
        onClick: () => navigate('/appointment'),
      },
      {
        key: '/my-appointments',
        icon: <FileTextOutlined />,
        label: '我的预约',
        onClick: () => navigate('/my-appointments'),
      },
      {
        key: '/second-doses',
        icon: <MedicineBoxOutlined />,
        label: '第二针管理',
        onClick: () => navigate('/second-doses'),
      },
    ];

    if (user.role === 'admin' || user.role === 'staff') {
      baseItems.push(
        { type: 'divider' },
        {
          key: '/admin',
          icon: <DashboardOutlined />,
          label: '后台管理',
          onClick: () => navigate('/admin'),
        },
        {
          key: '/staff/verify',
          icon: <QrcodeOutlined />,
          label: '扫码核销',
          onClick: () => navigate('/staff/verify'),
        },
        {
          key: '/staff/observation',
          icon: <ClockCircleOutlined />,
          label: '留观管理',
          onClick: () => navigate('/staff/observation'),
        }
      );
    }

    if (user.role === 'admin') {
      baseItems.push(
        { type: 'divider' },
        {
          key: '/admin/questionnaires',
          icon: <QuestionCircleOutlined />,
          label: '问卷管理',
          onClick: () => navigate('/admin/questionnaires'),
        },
        {
          key: '/admin/import',
          icon: <ImportOutlined />,
          label: '数据导入',
          onClick: () => navigate('/admin/import'),
        }
      );
    }

    return baseItems;
  };

  const userMenuItems: MenuProps['items'] = [
    {
      key: 'profile',
      icon: <UserOutlined />,
      label: `${user.real_name} (${user.role === 'admin' ? '管理员' : user.role === 'staff' ? '工作人员' : '居民'})`,
      disabled: true,
    },
    { type: 'divider' },
    {
      key: 'logout',
      icon: <LogoutOutlined />,
      label: '退出登录',
      onClick: onLogout,
    },
  ];

  const selectedKey = location.pathname;

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider
        breakpoint="lg"
        collapsedWidth="0"
        style={{ backgroundColor: '#001529' }}
      >
        <div style={{
          height: 64,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          color: 'white',
          fontSize: 18,
          fontWeight: 'bold',
          borderBottom: '1px solid #303f50'
        }}>
          💉 疫苗预约系统
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[selectedKey]}
          items={getMenuItems()}
          style={{ borderRight: 0 }}
        />
      </Sider>
      <Layout>
        <Header style={{
          padding: '0 24px',
          background: '#fff',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'flex-end',
          boxShadow: '0 1px 4px rgba(0,21,41,0.08)'
        }}>
          <Dropdown menu={{ items: userMenuItems }} placement="bottomRight">
            <Button type="text" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <Avatar icon={<UserOutlined />} />
              <span>{user.real_name}</span>
            </Button>
          </Dropdown>
        </Header>
        <Content style={{ margin: '24px', padding: 24, background: '#fff', minHeight: 280 }}>
          {children}
        </Content>
      </Layout>
    </Layout>
  );
};

export default MainLayout;
