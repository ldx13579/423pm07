import React, { useState, useEffect } from 'react';
import {
  Card,
  Table,
  Button,
  Space,
  Tag,
  message,
  Modal,
  Statistic,
  Row,
  Col,
  Descriptions,
  Badge
} from 'antd';
import {
  ClockCircleOutlined,
  BellOutlined,
  CheckCircleOutlined,
  ReloadOutlined,
  PlayCircleOutlined
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';

import { observationAPI, appointmentAPI } from '../services/api';
import { ObservationRecord, Appointment, VaccinationRecord } from '../types';

const ObservationPage: React.FC = () => {
  const [loading, setLoading] = useState(false);
  const [observations, setObservations] = useState<ObservationRecord[]>([]);
  const [selectedRecord, setSelectedRecord] = useState<ObservationRecord | null>(null);
  const [detailVisible, setDetailVisible] = useState(false);
  const [appointment, setAppointment] = useState<Appointment | null>(null);

  const loadObservations = async () => {
    setLoading(true);
    try {
      const today = new Date().toISOString().split('T')[0];
      message.success('请从接种记录页面查看留观信息');
      setObservations([]);
    } catch (error: any) {
      message.error(error.response?.data?.detail || '加载数据失败');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadObservations();
  }, []);

  const getStatusBadge = (record: ObservationRecord) => {
    if (record.is_completed) {
      return <Tag color="success">已完成</Tag>;
    }
    
    if (record.remaining_seconds <= 0) {
      return <Tag color="green">时间到</Tag>;
    }
    
    if (record.remaining_seconds <= 300) {
      return <Tag color="orange">即将结束</Tag>;
    }
    
    return <Tag color="processing">留观中</Tag>;
  };

  const formatRemainingTime = (seconds: number) => {
    if (seconds <= 0) {
      return '00:00';
    }
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
  };

  const handleViewDetail = (record: ObservationRecord) => {
    setSelectedRecord(record);
    setDetailVisible(true);
  };

  const handleSendReminder = async (record: ObservationRecord) => {
    try {
      await observationAPI.sendReminder(record.id);
      message.success('已发送留观结束提醒');
      loadObservations();
    } catch (error: any) {
      message.error(error.response?.data?.detail || '发送提醒失败');
    }
  };

  const handleComplete = async (record: ObservationRecord) => {
    if (record.remaining_seconds > 0) {
      Modal.confirm({
        title: '确认完成留观',
        content: `留观时间未满，还需等待 ${Math.floor(record.remaining_seconds / 60)} 分钟。确定要提前结束吗？`,
        okText: '确定',
        okType: 'danger',
        cancelText: '取消',
        onOk: async () => {
          try {
            await observationAPI.completeObservation(record.id);
            message.success('留观已完成');
            loadObservations();
          } catch (error: any) {
            message.error(error.response?.data?.detail || '操作失败');
          }
        }
      });
    } else {
      try {
        await observationAPI.completeObservation(record.id);
        message.success('留观已完成');
        loadObservations();
      } catch (error: any) {
        message.error(error.response?.data?.detail || '操作失败');
      }
    }
  };

  const columns: ColumnsType<ObservationRecord> = [
    {
      title: 'ID',
      dataIndex: 'id',
      key: 'id',
      width: 80,
    },
    {
      title: '开始时间',
      dataIndex: 'start_time',
      key: 'start_time',
      render: (time) => new Date(time).toLocaleString('zh-CN'),
    },
    {
      title: '剩余时间',
      key: 'remaining',
      render: (_, record) => {
        if (record.is_completed) {
          return <Tag color="success">已完成</Tag>;
        }
        return (
          <Space>
            <ClockCircleOutlined />
            <span style={{ 
              fontWeight: 'bold',
              color: record.remaining_seconds <= 300 ? '#fa8c16' : '#1890ff',
              fontSize: 18
            }}>
              {formatRemainingTime(record.remaining_seconds)}
            </span>
          </Space>
        );
      },
    },
    {
      title: '状态',
      key: 'status',
      render: (_, record) => getStatusBadge(record),
    },
    {
      title: '操作',
      key: 'action',
      render: (_, record) => (
        <Space>
          <Button size="small" onClick={() => handleViewDetail(record)}>
            详情
          </Button>
          {!record.is_completed && !record.reminder_sent && record.remaining_seconds <= 0 && (
            <Button
              size="small"
              type="primary"
              icon={<BellOutlined />}
              onClick={() => handleSendReminder(record)}
            >
              发送提醒
            </Button>
          )}
          {!record.is_completed && (
            <Button
              size="small"
              type="primary"
              icon={<CheckCircleOutlined />}
              onClick={() => handleComplete(record)}
            >
              完成留观
            </Button>
          )}
        </Space>
      ),
    },
  ];

  const activeCount = observations.filter(o => !o.is_completed && o.remaining_seconds > 0).length;
  const completedCount = observations.filter(o => o.is_completed).length;
  const readyCount = observations.filter(o => !o.is_completed && o.remaining_seconds <= 0).length;

  return (
    <div>
      <Card
        title={
          <Space>
            <ClockCircleOutlined />
            <span>留观管理</span>
          </Space>
        }
        extra={
          <Button
            icon={<ReloadOutlined />}
            onClick={loadObservations}
            loading={loading}
          >
            刷新
          </Button>
        }
      >
        <Row gutter={16} style={{ marginBottom: 24 }}>
          <Col span={6}>
            <Card>
              <Statistic
                title="留观中"
                value={activeCount}
                prefix={<Badge status="processing" />}
                valueStyle={{ color: '#1890ff' }}
              />
            </Card>
          </Col>
          <Col span={6}>
            <Card>
              <Statistic
                title="时间到待通知"
                value={readyCount}
                prefix={<Badge status="warning" />}
                valueStyle={{ color: '#fa8c16' }}
              />
            </Card>
          </Col>
          <Col span={6}>
            <Card>
              <Statistic
                title="已完成"
                value={completedCount}
                prefix={<Badge status="success" />}
                valueStyle={{ color: '#52c41a' }}
              />
            </Card>
          </Col>
          <Col span={6}>
            <Card>
              <Statistic
                title="今日总数"
                value={observations.length}
              />
            </Card>
          </Col>
        </Row>

        <Table
          columns={columns}
          dataSource={observations}
          rowKey="id"
          loading={loading}
          pagination={{
            showSizeChanger: true,
            showQuickJumper: true,
            showTotal: (total) => `共 ${total} 条记录`,
          }}
        />
      </Card>

      <Modal
        title="留观记录详情"
        open={detailVisible}
        onCancel={() => setDetailVisible(false)}
        footer={null}
        width={600}
      >
        {selectedRecord && (
          <Descriptions bordered column={1}>
            <Descriptions.Item label="留观记录ID">{selectedRecord.id}</Descriptions.Item>
            <Descriptions.Item label="接种记录ID">{selectedRecord.vaccination_record_id}</Descriptions.Item>
            <Descriptions.Item label="开始时间">
              {new Date(selectedRecord.start_time).toLocaleString('zh-CN')}
            </Descriptions.Item>
            <Descriptions.Item label="结束时间">
              {selectedRecord.end_time 
                ? new Date(selectedRecord.end_time).toLocaleString('zh-CN')
                : '-'
              }
            </Descriptions.Item>
            <Descriptions.Item label="规定时长">
              {selectedRecord.duration_minutes} 分钟
            </Descriptions.Item>
            <Descriptions.Item label="剩余时间">
              {selectedRecord.is_completed 
                ? '已完成' 
                : formatRemainingTime(selectedRecord.remaining_seconds)
              }
            </Descriptions.Item>
            <Descriptions.Item label="状态">
              {getStatusBadge(selectedRecord)}
            </Descriptions.Item>
            <Descriptions.Item label="是否已发送提醒">
              {selectedRecord.reminder_sent ? <Tag color="success">已发送</Tag> : <Tag>未发送</Tag>}
            </Descriptions.Item>
            {selectedRecord.notes && (
              <Descriptions.Item label="备注">{selectedRecord.notes}</Descriptions.Item>
            )}
          </Descriptions>
        )}
      </Modal>
    </div>
  );
};

export default ObservationPage;
