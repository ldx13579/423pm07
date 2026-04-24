import React, { useEffect, useState } from 'react';
import {
  Card,
  Form,
  Select,
  DatePicker,
  Button,
  Row,
  Col,
  message,
  Spin,
  Tag,
  Divider,
  List,
} from 'antd';
import { CalendarOutlined, MedicineBoxOutlined, EnvironmentOutlined, ClockCircleOutlined } from '@ant-design/icons';
import dayjs from 'dayjs';

import {
  Archive,
  Vaccine,
  VaccinationPoint,
  TimeSlot,
  CreateAppointmentRequest,
} from '../types';
import { archiveAPI, vaccineAPI, pointAPI, appointmentAPI } from '../services/api';

const { Option } = Select;
const { RangePicker } = DatePicker;

const AppointmentPage: React.FC = () => {
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [archives, setArchives] = useState<Archive[]>([]);
  const [vaccines, setVaccines] = useState<Vaccine[]>([]);
  const [points, setPoints] = useState<VaccinationPoint[]>([]);
  const [timeSlots, setTimeSlots] = useState<TimeSlot[]>([]);
  const [selectedTimeSlot, setSelectedTimeSlot] = useState<TimeSlot | null>(null);

  const [selectedVaccineId, setSelectedVaccineId] = useState<number | null>(null);
  const [selectedPointId, setSelectedPointId] = useState<number | null>(null);
  const [dateRange, setDateRange] = useState<[dayjs.Dayjs, dayjs.Dayjs] | null>(null);

  useEffect(() => {
    const fetchInitialData = async () => {
      try {
        setLoading(true);
        const [archivesData, vaccinesData, pointsData] = await Promise.all([
          archiveAPI.getArchives(),
          vaccineAPI.getVaccines({ is_active: true }),
          pointAPI.getPoints({ is_active: true }),
        ]);

        setArchives(archivesData);
        setVaccines(vaccinesData);
        setPoints(pointsData);
      } catch (error: any) {
        message.error('获取数据失败');
      } finally {
        setLoading(false);
      }
    };

    fetchInitialData();
  }, []);

  useEffect(() => {
    if (selectedPointId && selectedVaccineId) {
      fetchTimeSlots();
    } else {
      setTimeSlots([]);
    }
  }, [selectedPointId, selectedVaccineId, dateRange]);

  const fetchTimeSlots = async () => {
    if (!selectedPointId || !selectedVaccineId) return;

    try {
      setLoading(true);
      const params: { vaccine_id: number; is_active: boolean; start_date?: string; end_date?: string } = {
        vaccine_id: selectedVaccineId,
        is_active: true,
      };

      if (dateRange) {
        params.start_date = dateRange[0].format('YYYY-MM-DD');
        params.end_date = dateRange[1].format('YYYY-MM-DD');
      }

      const data = await pointAPI.getTimeSlots(selectedPointId, params);
      setTimeSlots(data);
    } catch (error: any) {
      message.error('获取时段失败');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async () => {
    if (!selectedTimeSlot) {
      message.warning('请选择预约时段');
      return;
    }

    try {
      const values = await form.validateFields();
      setSubmitting(true);

      const request: CreateAppointmentRequest = {
        archive_id: values.archive_id,
        vaccine_id: selectedTimeSlot.vaccine_id,
        point_id: selectedTimeSlot.point_id,
        time_slot_id: selectedTimeSlot.id,
      };

      await appointmentAPI.createAppointment(request);
      message.success('预约成功！');
      
      setSelectedTimeSlot(null);
      form.resetFields();
      fetchTimeSlots();
    } catch (error: any) {
      message.error(error.response?.data?.detail || '预约失败');
    } finally {
      setSubmitting(false);
    }
  };

  const groupTimeSlotsByDate = () => {
    const grouped: Record<string, TimeSlot[]> = {};
    timeSlots.forEach((slot) => {
      if (!grouped[slot.date]) {
        grouped[slot.date] = [];
      }
      grouped[slot.date].push(slot);
    });
    return grouped;
  };

  const groupedSlots = groupTimeSlotsByDate();

  return (
    <div>
      <Card title="预约接种" style={{ marginBottom: 16 }}>
        <Form
          form={form}
          layout="vertical"
          initialValues={{}}
        >
          <Row gutter={16}>
            <Col xs={24} md={12}>
              <Form.Item
                name="archive_id"
                label="接种人"
                rules={[{ required: true, message: '请选择接种人' }]}
              >
                <Select placeholder="请选择接种档案" allowClear>
                  {archives.map((archive) => (
                    <Option key={archive.id} value={archive.id}>
                      {archive.real_name}
                      {archive.is_primary && ' (本人)'}
                      {archive.relation && ` - ${archive.relation}`}
                    </Option>
                  ))}
                </Select>
              </Form.Item>
            </Col>
            <Col xs={24} md={12}>
              <Form.Item
                label="疫苗种类"
                rules={[{ required: true, message: '请选择疫苗' }]}
              >
                <Select
                  placeholder="请选择疫苗"
                  allowClear
                  value={selectedVaccineId}
                  onChange={(value) => {
                    setSelectedVaccineId(value);
                    setSelectedTimeSlot(null);
                  }}
                >
                  {vaccines.map((vaccine) => (
                    <Option key={vaccine.id} value={vaccine.id}>
                      <MedicineBoxOutlined style={{ marginRight: 8 }} />
                      {vaccine.name}
                      <Tag color="blue" style={{ marginLeft: 8 }}>
                        库存: {vaccine.total_stock - vaccine.used_stock}
                      </Tag>
                    </Option>
                  ))}
                </Select>
              </Form.Item>
            </Col>
          </Row>

          <Row gutter={16}>
            <Col xs={24} md={12}>
              <Form.Item
                label="接种点"
                rules={[{ required: true, message: '请选择接种点' }]}
              >
                <Select
                  placeholder="请选择接种点"
                  allowClear
                  value={selectedPointId}
                  onChange={(value) => {
                    setSelectedPointId(value);
                    setSelectedTimeSlot(null);
                  }}
                >
                  {points.map((point) => (
                    <Option key={point.id} value={point.id}>
                      <EnvironmentOutlined style={{ marginRight: 8 }} />
                      {point.name} - {point.address}
                    </Option>
                  ))}
                </Select>
              </Form.Item>
            </Col>
            <Col xs={24} md={12}>
              <Form.Item label="日期范围">
                <RangePicker
                  style={{ width: '100%' }}
                  value={dateRange}
                  onChange={(dates) => {
                    setDateRange(dates as [dayjs.Dayjs, dayjs.Dayjs] | null);
                    setSelectedTimeSlot(null);
                  }}
                  disabledDate={(current) => current && current < dayjs().startOf('day')}
                />
              </Form.Item>
            </Col>
          </Row>
        </Form>
      </Card>

      {selectedVaccineId && selectedPointId ? (
        <Card title="可预约时段">
          <Spin spinning={loading}>
            {Object.keys(groupedSlots).length === 0 ? (
              <div style={{ textAlign: 'center', color: '#999', padding: '40px' }}>
                暂无可预约时段
              </div>
            ) : (
              <div>
                {Object.keys(groupedSlots)
                  .sort()
                  .map((date) => (
                    <div key={date}>
                      <Divider orientation="left">
                        <CalendarOutlined style={{ marginRight: 8 }} />
                        {date}
                      </Divider>
                      <List
                        grid={{ gutter: 16, xs: 1, sm: 2, md: 3, lg: 4, xl: 5 }}
                        dataSource={groupedSlots[date]}
                        renderItem={(slot) => {
                          const isAvailable = slot.current_count < slot.max_capacity;
                          const isSelected = selectedTimeSlot?.id === slot.id;

                          return (
                            <List.Item>
                              <Card
                                size="small"
                                hoverable={isAvailable}
                                style={{
                                  cursor: isAvailable ? 'pointer' : 'not-allowed',
                                  borderColor: isSelected ? '#1890ff' : '#f0f0f0',
                                  backgroundColor: isSelected ? '#e6f7ff' : isAvailable ? '#fff' : '#f5f5f5',
                                }}
                                onClick={() => {
                                  if (isAvailable) {
                                    setSelectedTimeSlot(isSelected ? null : slot);
                                  }
                                }}
                              >
                                <div style={{ textAlign: 'center' }}>
                                  <div style={{ fontSize: 16, fontWeight: 'bold', marginBottom: 8 }}>
                                    <ClockCircleOutlined style={{ marginRight: 4 }} />
                                    {slot.start_time} - {slot.end_time}
                                  </div>
                                  <div>
                                    <Tag color={isAvailable ? 'green' : 'red'}>
                                      剩余: {slot.max_capacity - slot.current_count} / {slot.max_capacity}
                                    </Tag>
                                  </div>
                                </div>
                              </Card>
                            </List.Item>
                          );
                        }}
                      />
                    </div>
                  ))}
              </div>
            )}
          </Spin>
        </Card>
      ) : null}

      {selectedTimeSlot && (
        <Card style={{ marginTop: 16 }}>
          <div style={{ textAlign: 'center' }}>
            <div style={{ fontSize: 16, marginBottom: 16 }}>
              已选择：{selectedTimeSlot.date} {selectedTimeSlot.start_time} - {selectedTimeSlot.end_time}
            </div>
            <Button type="primary" size="large" loading={submitting} onClick={handleSubmit}>
              确认预约
            </Button>
          </div>
        </Card>
      )}
    </div>
  );
};

export default AppointmentPage;
