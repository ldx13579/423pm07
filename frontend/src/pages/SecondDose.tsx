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
  DatePicker,
  Select,
  Form,
  InputNumber,
  Divider
} from 'antd';
import {
  CalendarOutlined,
  BellOutlined,
  CheckCircleOutlined,
  ReloadOutlined,
  PlusOutlined,
  ClockCircleOutlined
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import dayjs, { Dayjs } from 'dayjs';

import { secondDoseAPI, vaccineAPI, pointAPI, archiveAPI } from '../services/api';
import { SecondDoseSchedule, Vaccine, VaccinationPoint, Archive, TimeSlot } from '../types';

const { RangePicker } = DatePicker;
const { Option } = Select;

const SecondDosePage: React.FC<{ isAdmin?: boolean }> = ({ isAdmin = false }) => {
  const [loading, setLoading] = useState(false);
  const [schedules, setSchedules] = useState<SecondDoseSchedule[]>([]);
  const [vaccines, setVaccines] = useState<Vaccine[]>([]);
  const [points, setPoints] = useState<VaccinationPoint[]>([]);
  const [archives, setArchives] = useState<Archive[]>([]);
  const [selectedSchedule, setSelectedSchedule] = useState<SecondDoseSchedule | null>(null);
  const [detailVisible, setDetailVisible] = useState(false);
  const [bookVisible, setBookVisible] = useState(false);
  const [availableSlots, setAvailableSlots] = useState<TimeSlot[]>([]);
  const [selectedVaccine, setSelectedVaccine] = useState<number | null>(null);
  const [selectedPoint, setSelectedPoint] = useState<number | null>(null);
  const [form] = Form.useForm();

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setLoading(true);
    try {
      const [vaccinesData, pointsData] = await Promise.all([
        vaccineAPI.getVaccines({ is_active: true }),
        pointAPI.getPoints({ is_active: true }),
      ]);
      setVaccines(vaccinesData);
      setPoints(pointsData);
      
      await loadSchedules();
    } catch (error: any) {
      message.error(error.response?.data?.detail || '加载数据失败');
    } finally {
      setLoading(false);
    }
  };

  const loadSchedules = async () => {
    try {
      if (isAdmin) {
        const result = await secondDoseAPI.getSchedules({ limit: 1000 });
        setSchedules(result.data);
      } else {
        const data = await secondDoseAPI.getMySchedules();
        setSchedules(data);
      }
    } catch (error: any) {
      console.error('加载第二针计划失败:', error);
    }
  };

  const getStatusBadge = (status: string) => {
    const statusMap: Record<string, { color: string; text: string }> = {
      pending: { color: 'processing', text: '待预约' },
      booked: { color: 'warning', text: '已预约' },
      completed: { color: 'success', text: '已完成' },
      cancelled: { color: 'default', text: '已取消' },
    };
    const info = statusMap[status] || { color: 'default', text: status };
    return <Tag color={info.color}>{info.text}</Tag>;
  };

  const handleViewDetail = (record: SecondDoseSchedule) => {
    setSelectedSchedule(record);
    setDetailVisible(true);
  };

  const handleBook = (record: SecondDoseSchedule) => {
    setSelectedSchedule(record);
    setSelectedVaccine(record.vaccine_id);
    setSelectedPoint(null);
    setAvailableSlots([]);
    form.resetFields();
    setBookVisible(true);
  };

  const handlePointChange = async (pointId: number) => {
    if (!selectedVaccine) return;
    
    setSelectedPoint(pointId);
    try {
      const slots = await pointAPI.getTimeSlots(pointId, {
        vaccine_id: selectedVaccine,
        is_active: true,
      });
      const available = slots.filter(s => s.current_count < s.max_capacity);
      setAvailableSlots(available);
    } catch (error: any) {
      message.error('加载时间段失败');
    }
  };

  const handleSubmitBooking = async (values: any) => {
    if (!selectedSchedule) return;
    
    try {
      await secondDoseAPI.bookSecondDose(selectedSchedule.id, values.time_slot_id);
      message.success('预约成功');
      setBookVisible(false);
      loadSchedules();
    } catch (error: any) {
      message.error(error.response?.data?.detail || '预约失败');
    }
  };

  const handleCheckReminders = async () => {
    try {
      const result = await secondDoseAPI.checkReminders();
      message.success(result.message || '已检查提醒');
      loadSchedules();
    } catch (error: any) {
      message.error(error.response?.data?.detail || '检查提醒失败');
    }
  };

  const columns: ColumnsType<SecondDoseSchedule> = [
    {
      title: 'ID',
      dataIndex: 'id',
      key: 'id',
      width: 80,
    },
    {
      title: '推荐日期',
      dataIndex: 'recommended_date',
      key: 'recommended_date',
      render: (date) => {
        const d = dayjs(date);
        const daysUntil = d.diff(dayjs(), 'day');
        return (
          <Space>
            <span>{d.format('YYYY-MM-DD')}</span>
            {daysUntil > 0 && <Tag color="blue">还有{daysUntil}天</Tag>}
            {daysUntil === 0 && <Tag color="orange">今天</Tag>}
            {daysUntil < 0 && <Tag color="red">已过{Math.abs(daysUntil)}天</Tag>}
          </Space>
        );
      },
    },
    {
      title: '间隔天数',
      dataIndex: 'interval_days',
      key: 'interval_days',
      render: (days) => `${days} 天`,
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status) => getStatusBadge(status),
    },
    {
      title: '提醒情况',
      key: 'reminders',
      render: (_, record) => (
        <Space size={0}>
          {record.reminder_sent_7d ? (
            <Tag color="success">7天</Tag>
          ) : (
            <Tag>7天</Tag>
          )}
          {record.reminder_sent_3d ? (
            <Tag color="success">3天</Tag>
          ) : (
            <Tag>3天</Tag>
          )}
          {record.reminder_sent_1d ? (
            <Tag color="success">1天</Tag>
          ) : (
            <Tag>1天</Tag>
          )}
        </Space>
      ),
    },
    {
      title: '操作',
      key: 'action',
      render: (_, record) => (
        <Space>
          <Button size="small" onClick={() => handleViewDetail(record)}>
            详情
          </Button>
          {record.status === 'pending' && !isAdmin && (
            <Button
              size="small"
              type="primary"
              icon={<PlusOutlined />}
              onClick={() => handleBook(record)}
            >
              预约
            </Button>
          )}
        </Space>
      ),
    },
  ];

  const pendingCount = schedules.filter(s => s.status === 'pending').length;
  const bookedCount = schedules.filter(s => s.status === 'booked').length;
  const completedCount = schedules.filter(s => s.status === 'completed').length;

  return (
    <div>
      <Card
        title={
          <Space>
            <CalendarOutlined />
            <span>第二针预约管理</span>
          </Space>
        }
        extra={
          <Space>
            {isAdmin && (
              <Button
                icon={<BellOutlined />}
                onClick={handleCheckReminders}
              >
                检查提醒
              </Button>
            )}
            <Button
              icon={<ReloadOutlined />}
              onClick={loadData}
              loading={loading}
            >
              刷新
            </Button>
          </Space>
        }
      >
        <Row gutter={16} style={{ marginBottom: 24 }}>
          <Col span={6}>
            <Card>
              <Statistic
                title="待预约"
                value={pendingCount}
                valueStyle={{ color: '#1890ff' }}
              />
            </Card>
          </Col>
          <Col span={6}>
            <Card>
              <Statistic
                title="已预约"
                value={bookedCount}
                valueStyle={{ color: '#fa8c16' }}
              />
            </Card>
          </Col>
          <Col span={6}>
            <Card>
              <Statistic
                title="已完成"
                value={completedCount}
                valueStyle={{ color: '#52c41a' }}
              />
            </Card>
          </Col>
          <Col span={6}>
            <Card>
              <Statistic
                title="总计"
                value={schedules.length}
              />
            </Card>
          </Col>
        </Row>

        <Table
          columns={columns}
          dataSource={schedules}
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
        title="第二针计划详情"
        open={detailVisible}
        onCancel={() => setDetailVisible(false)}
        footer={null}
        width={600}
      >
        {selectedSchedule && (
          <Descriptions bordered column={1}>
            <Descriptions.Item label="计划ID">{selectedSchedule.id}</Descriptions.Item>
            <Descriptions.Item label="推荐日期">
              {dayjs(selectedSchedule.recommended_date).format('YYYY-MM-DD')}
            </Descriptions.Item>
            <Descriptions.Item label="实际日期">
              {selectedSchedule.actual_date 
                ? dayjs(selectedSchedule.actual_date).format('YYYY-MM-DD')
                : '-'
              }
            </Descriptions.Item>
            <Descriptions.Item label="间隔天数">
              {selectedSchedule.interval_days} 天
            </Descriptions.Item>
            <Descriptions.Item label="状态">
              {getStatusBadge(selectedSchedule.status)}
            </Descriptions.Item>
            <Descriptions.Item label="预约ID">
              {selectedSchedule.appointment_id || '-'}
            </Descriptions.Item>
            <Descriptions.Item label="提醒发送情况">
              <Space>
                7天前: {selectedSchedule.reminder_sent_7d ? '已发送' : '未发送'}
                <Divider type="vertical" />
                3天前: {selectedSchedule.reminder_sent_3d ? '已发送' : '未发送'}
                <Divider type="vertical" />
                1天前: {selectedSchedule.reminder_sent_1d ? '已发送' : '未发送'}
              </Space>
            </Descriptions.Item>
          </Descriptions>
        )}
      </Modal>

      <Modal
        title="预约第二针"
        open={bookVisible}
        onCancel={() => setBookVisible(false)}
        footer={null}
        width={600}
      >
        <Form form={form} layout="vertical" onFinish={handleSubmitBooking}>
          <Form.Item label="疫苗" required>
            <Select
              value={selectedVaccine}
              disabled
              style={{ width: '100%' }}
            >
              {vaccines.map(v => (
                <Option key={v.id} value={v.id}>{v.name}</Option>
              ))}
            </Select>
          </Form.Item>

          <Form.Item
            label="接种点"
            name="point_id"
            rules={[{ required: true, message: '请选择接种点' }]}
          >
            <Select
              placeholder="请选择接种点"
              onChange={handlePointChange}
            >
              {points.map(p => (
                <Option key={p.id} value={p.id}>{p.name}</Option>
              ))}
            </Select>
          </Form.Item>

          <Form.Item
            label="时间段"
            name="time_slot_id"
            rules={[{ required: true, message: '请选择时间段' }]}
          >
            <Select
              placeholder="请选择时间段"
              disabled={!selectedPoint}
            >
              {availableSlots.map(slot => (
                <Option key={slot.id} value={slot.id}>
                  {dayjs(slot.date).format('YYYY-MM-DD')} {slot.start_time}-{slot.end_time}
                  ({slot.max_capacity - slot.current_count}个名额)
                </Option>
              ))}
            </Select>
          </Form.Item>

          <Form.Item style={{ marginBottom: 0, textAlign: 'right' }}>
            <Space>
              <Button onClick={() => setBookVisible(false)}>取消</Button>
              <Button type="primary" htmlType="submit">确认预约</Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default SecondDosePage;
