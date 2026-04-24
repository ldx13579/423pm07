import React, { useEffect, useState } from 'react';
import {
  Card,
  Row,
  Col,
  Statistic,
  Table,
  message,
  Spin,
  Progress,
  Tag,
} from 'antd';
import {
  DashboardOutlined,
  MedicineBoxOutlined,
  CalendarOutlined,
  EnvironmentOutlined,
} from '@ant-design/icons';

import { User, AppointmentStatistics, PointStatistics, VaccineStatistics } from '../types';
import { adminAPI } from '../services/api';

interface AdminDashboardProps {
  user: User;
}

const AdminDashboard: React.FC<AdminDashboardProps> = ({ user }) => {
  const [loading, setLoading] = useState(false);
  const [appointmentStats, setAppointmentStats] = useState<AppointmentStatistics | null>(null);
  const [pointStats, setPointStats] = useState<PointStatistics[]>([]);
  const [vaccineStats, setVaccineStats] = useState<VaccineStatistics[]>([]);
  const [todayStats, setTodayStats] = useState<any>(null);

  useEffect(() => {
    fetchStatistics();
  }, []);

  const fetchStatistics = async () => {
    try {
      setLoading(true);
      const [appointmentData, pointData, vaccineData, todayData] = await Promise.all([
        adminAPI.getAppointmentStatistics(),
        adminAPI.getPointStatistics(),
        adminAPI.getVaccineStatistics(),
        adminAPI.getTodayStats(),
      ]);

      setAppointmentStats(appointmentData);
      setPointStats(pointData);
      setVaccineStats(vaccineData);
      setTodayStats(todayData);
    } catch (error: any) {
      message.error('获取统计数据失败');
    } finally {
      setLoading(false);
    }
  };

  const vaccineColumns = [
    {
      title: '疫苗名称',
      dataIndex: 'vaccine_name',
      key: 'vaccine_name',
    },
    {
      title: '总库存',
      dataIndex: 'total_stock',
      key: 'total_stock',
    },
    {
      title: '已使用',
      dataIndex: 'used_stock',
      key: 'used_stock',
    },
    {
      title: '剩余库存',
      dataIndex: 'remaining_stock',
      key: 'remaining_stock',
      render: (value: number) => (
        <Tag color={value > 0 ? 'green' : 'red'}>{value}</Tag>
      ),
    },
    {
      title: '库存状态',
      key: 'status',
      render: (_: any, record: VaccineStatistics) => {
        const rate = record.total_stock > 0 ? (record.remaining_stock / record.total_stock) * 100 : 0;
        return (
          <Progress
            percent={Math.round(rate)}
            size="small"
            status={rate > 30 ? 'normal' : 'exception'}
          />
        );
      },
    },
  ];

  const pointColumns = [
    {
      title: '接种点',
      dataIndex: 'point_name',
      key: 'point_name',
    },
    {
      title: '总容量',
      dataIndex: 'total_capacity',
      key: 'total_capacity',
    },
    {
      title: '已预约',
      dataIndex: 'booked_count',
      key: 'booked_count',
    },
    {
      title: '剩余',
      dataIndex: 'remaining_count',
      key: 'remaining_count',
    },
    {
      title: '预约率',
      key: 'rate',
      render: (_: any, record: PointStatistics) => (
        <Progress
          percent={Math.round(record.reservation_rate)}
          size="small"
          format={(percent) => `${percent}%`}
        />
      ),
    },
  ];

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
        后台管理仪表盘
      </div>

      {todayStats && (
        <Card title="今日统计" style={{ marginBottom: 16 }}>
          <Row gutter={[16, 16]}>
            <Col xs={12} sm={6}>
              <Statistic
                title="今日预约"
                value={todayStats.total_appointments_today || 0}
                prefix={<CalendarOutlined />}
              />
            </Col>
            <Col xs={12} sm={6}>
              <Statistic
                title="已完成"
                value={todayStats.completed_today || 0}
                prefix={<MedicineBoxOutlined />}
                valueStyle={{ color: '#52c41a' }}
              />
            </Col>
            <Col xs={12} sm={6}>
              <Statistic
                title="待接种"
                value={todayStats.pending_today || 0}
                prefix={<EnvironmentOutlined />}
                valueStyle={{ color: '#fa8c16' }}
              />
            </Col>
            <Col xs={12} sm={6}>
              <Statistic
                title="剩余容量"
                value={todayStats.remaining_capacity || 0}
                prefix={<DashboardOutlined />}
              />
            </Col>
          </Row>
        </Card>
      )}

      {appointmentStats && (
        <Card title="总体预约统计" style={{ marginBottom: 16 }}>
          <Row gutter={[16, 16]}>
            <Col xs={12} sm={6}>
              <Statistic
                title="总预约数"
                value={appointmentStats.total_appointments}
                prefix={<CalendarOutlined />}
              />
            </Col>
            <Col xs={12} sm={6}>
              <Statistic
                title="待处理"
                value={appointmentStats.pending_appointments}
                prefix={<EnvironmentOutlined />}
                valueStyle={{ color: '#fa8c16' }}
              />
            </Col>
            <Col xs={12} sm={6}>
              <Statistic
                title="已完成"
                value={appointmentStats.completed_appointments}
                prefix={<MedicineBoxOutlined />}
                valueStyle={{ color: '#52c41a' }}
              />
            </Col>
            <Col xs={12} sm={6}>
              <Statistic
                title="已取消"
                value={appointmentStats.cancelled_appointments}
                prefix={<DashboardOutlined />}
                valueStyle={{ color: '#999' }}
              />
            </Col>
          </Row>
        </Card>
      )}

      <Row gutter={[16, 16]}>
        <Col xs={24} lg={12}>
          <Card title="疫苗库存统计">
            <Table
              columns={vaccineColumns}
              dataSource={vaccineStats}
              rowKey="vaccine_id"
              pagination={false}
              size="small"
            />
          </Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card title="接种点预约统计">
            <Table
              columns={pointColumns}
              dataSource={pointStats}
              rowKey="point_id"
              pagination={false}
              size="small"
            />
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default AdminDashboard;
