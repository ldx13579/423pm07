import React, { useEffect, useState } from 'react';
import { Card, Row, Col, Statistic, message, Spin } from 'antd';
import {
  UserOutlined,
  CalendarOutlined,
  CheckCircleOutlined,
  FileTextOutlined
} from '@ant-design/icons';

import { User, Appointment } from '../types';
import { appointmentAPI, archiveAPI } from '../services/api';

interface DashboardPageProps {
  user: User;
}

const DashboardPage: React.FC<DashboardPageProps> = ({ user }) => {
  const [loading, setLoading] = useState(true);
  const [stats, setStats] = useState({
    archiveCount: 0,
    pendingAppointments: 0,
    completedAppointments: 0,
  });
  const [recentAppointments, setRecentAppointments] = useState<Appointment[]>([]);

  useEffect(() => {
    const fetchDashboardData = async () => {
      try {
        setLoading(true);
        
        const [archives, appointments] = await Promise.all([
          archiveAPI.getArchives(),
          appointmentAPI.getAppointments(),
        ]);

        const pending = appointments.filter(a => a.status === 'pending' || a.status === 'confirmed').length;
        const completed = appointments.filter(a => a.status === 'completed').length;

        setStats({
          archiveCount: archives.length,
          pendingAppointments: pending,
          completedAppointments: completed,
        });

        const sortedAppointments = [...appointments]
          .sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())
          .slice(0, 5);
        setRecentAppointments(sortedAppointments);

      } catch (error: any) {
        message.error('获取数据失败');
      } finally {
        setLoading(false);
      }
    };

    fetchDashboardData();
  }, []);

  const getStatusText = (status: string) => {
    const statusMap: Record<string, string> = {
      pending: '待确认',
      confirmed: '已确认',
      completed: '已完成',
      cancelled: '已取消',
      expired: '已过期',
    };
    return statusMap[status] || status;
  };

  const getStatusColor = (status: string) => {
    const colorMap: Record<string, string> = {
      pending: 'orange',
      confirmed: 'blue',
      completed: 'green',
      cancelled: 'gray',
      expired: 'red',
    };
    return colorMap[status] || 'gray';
  };

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: '50px' }}>
        <Spin size="large" />
      </div>
    );
  }

  return (
    <div>
      <div style={{ marginBottom: 24, fontSize: 24, fontWeight: 'bold' }}>
        欢迎回来，{user.real_name} 👋
      </div>

      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="接种档案数"
              value={stats.archiveCount}
              prefix={<UserOutlined />}
              valueStyle={{ color: '#1890ff' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="待接种预约"
              value={stats.pendingAppointments}
              prefix={<CalendarOutlined />}
              valueStyle={{ color: '#fa8c16' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="已完成接种"
              value={stats.completedAppointments}
              prefix={<CheckCircleOutlined />}
              valueStyle={{ color: '#52c41a' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="预约总数"
              value={recentAppointments.length + stats.completedAppointments}
              prefix={<FileTextOutlined />}
              valueStyle={{ color: '#722ed1' }}
            />
          </Card>
        </Col>
      </Row>

      <Card title="最近预约记录">
        {recentAppointments.length === 0 ? (
          <div style={{ textAlign: 'center', color: '#999', padding: '20px' }}>
            暂无预约记录
          </div>
        ) : (
          <div>
            {recentAppointments.map((appointment) => (
              <div
                key={appointment.id}
                style={{
                  padding: '12px 0',
                  borderBottom: '1px solid #f0f0f0',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                }}
              >
                <div>
                  <div style={{ fontWeight: 'bold', marginBottom: 4 }}>
                    {appointment.vaccine?.name || '疫苗'}
                  </div>
                  <div style={{ color: '#666', fontSize: 13 }}>
                    {appointment.point?.name} | {appointment.appointment_date}
                  </div>
                </div>
                <div style={{
                  padding: '4px 12px',
                  borderRadius: 4,
                  backgroundColor: getStatusColor(appointment.status) === 'green' ? '#f6ffed' :
                    getStatusColor(appointment.status) === 'orange' ? '#fff7e6' :
                    getStatusColor(appointment.status) === 'blue' ? '#e6f7ff' : '#f5f5f5',
                  color: getStatusColor(appointment.status),
                  fontWeight: 'bold',
                }}>
                  {getStatusText(appointment.status)}
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
};

export default DashboardPage;
