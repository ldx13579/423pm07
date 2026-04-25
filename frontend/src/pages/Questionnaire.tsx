import React, { useState, useEffect } from 'react';
import {
  Card,
  Form,
  Radio,
  Checkbox,
  Input,
  Button,
  Space,
  message,
  Spin,
  Alert,
  Tag,
  Divider,
  Typography
} from 'antd';
import {
  ExclamationCircleOutlined,
  CheckCircleOutlined,
  WarningOutlined,
  ClockCircleOutlined
} from '@ant-design/icons';
import { useNavigate, useLocation } from 'react-router-dom';

import { questionnaireAPI, vaccineAPI, archiveAPI } from '../services/api';
import {
  Questionnaire,
  Question,
  SubmitQuestionnaireAnswer,
  SubmitQuestionnaireRequest,
  Vaccine,
  Archive
} from '../types';

const { Title, Text } = Typography;

interface QuestionnairePageProps {
  vaccineId?: number;
  archiveId?: number;
  appointmentId?: number;
  onComplete?: (response: any) => void;
  onCancel?: () => void;
}

const QuestionnairePage: React.FC<QuestionnairePageProps> = ({
  vaccineId,
  archiveId,
  appointmentId,
  onComplete,
  onCancel
}) => {
  const navigate = useNavigate();
  const location = useLocation();
  
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [questionnaire, setQuestionnaire] = useState<Questionnaire | null>(null);
  const [vaccine, setVaccine] = useState<Vaccine | null>(null);
  const [archives, setArchives] = useState<Archive[]>([]);
  const [selectedArchive, setSelectedArchive] = useState<number | null>(archiveId || null);
  const [form] = Form.useForm();
  const [result, setResult] = useState<{
    is_eligible: boolean;
    overall_risk: string;
    recommendation: string | null;
  } | null>(null);

  const searchParams = new URLSearchParams(location.search);
  const urlVaccineId = searchParams.get('vaccine_id');
  const urlArchiveId = searchParams.get('archive_id');

  useEffect(() => {
    const vid = vaccineId || (urlVaccineId ? parseInt(urlVaccineId) : null);
    const aid = archiveId || (urlArchiveId ? parseInt(urlArchiveId) : null);
    
    if (aid) {
      setSelectedArchive(aid);
    }
    
    loadData(vid);
  }, [vaccineId, archiveId, urlVaccineId, urlArchiveId]);

  const loadData = async (vid: number | null) => {
    setLoading(true);
    try {
      const archivesData = await archiveAPI.getArchives();
      setArchives(archivesData);
      
      if (vid) {
        const vaccineData = await vaccineAPI.getVaccine(vid);
        setVaccine(vaccineData);
        
        try {
          const questionnaireData = await questionnaireAPI.getActiveQuestionnaire(vid);
          setQuestionnaire(questionnaireData);
        } catch (error: any) {
          if (error.response?.status !== 404) {
            throw error;
          }
        }
      }
    } catch (error: any) {
      message.error(error.response?.data?.detail || '加载数据失败');
    } finally {
      setLoading(false);
    }
  };

  const getRiskColor = (risk: string) => {
    switch (risk) {
      case 'high': return 'red';
      case 'medium': return 'orange';
      case 'low': return 'green';
      default: return 'default';
    }
  };

  const getRiskText = (risk: string) => {
    switch (risk) {
      case 'high': return '高风险';
      case 'medium': return '中风险';
      case 'low': return '低风险';
      default: return '未知';
    }
  };

  const renderQuestion = (question: Question) => {
    const options = question.options ? (
      typeof question.options === 'string' ? JSON.parse(question.options) : question.options
    ) : [];

    switch (question.question_type) {
      case 'single_choice':
        return (
          <Form.Item
            name={String(question.id)}
            label={question.question_text}
            rules={question.is_required ? [{ required: true, message: '请选择一个选项' }] : []}
          >
            <Radio.Group>
              <Space direction="vertical">
                {options.map((opt: string, idx: number) => (
                  <Radio key={idx} value={opt}>{opt}</Radio>
                ))}
              </Space>
            </Radio.Group>
          </Form.Item>
        );
      
      case 'multiple_choice':
        return (
          <Form.Item
            name={String(question.id)}
            label={question.question_text}
            rules={question.is_required ? [{ required: true, message: '请选择至少一个选项' }] : []}
            valuePropName="checked"
          >
            <Checkbox.Group>
              <Space direction="vertical">
                {options.map((opt: string, idx: number) => (
                  <Checkbox key={idx} value={opt}>{opt}</Checkbox>
                ))}
              </Space>
            </Checkbox.Group>
          </Form.Item>
        );
      
      case 'boolean':
        return (
          <Form.Item
            name={String(question.id)}
            label={question.question_text}
            rules={question.is_required ? [{ required: true, message: '请选择' }] : []}
          >
            <Radio.Group>
              <Radio value="yes">是</Radio>
              <Radio value="no">否</Radio>
            </Radio.Group>
          </Form.Item>
        );
      
      case 'text':
        return (
          <Form.Item
            name={String(question.id)}
            label={question.question_text}
            rules={question.is_required ? [{ required: true, message: '请填写' }] : []}
          >
            <Input.TextArea rows={3} placeholder="请输入您的回答..." />
          </Form.Item>
        );
      
      default:
        return null;
    }
  };

  const handleSubmit = async (values: any) => {
    if (!questionnaire) {
      message.error('问卷不存在');
      return;
    }

    if (!selectedArchive) {
      message.error('请选择接种档案');
      return;
    }

    const answers: SubmitQuestionnaireAnswer[] = [];
    const sortedQuestions = [...(questionnaire.questions || [])].sort((a, b) => a.order - b.order);
    
    for (const question of sortedQuestions) {
      const value = values[String(question.id)];
      
      if (question.is_required && (value === undefined || value === null)) {
        message.error(`请填写问题: ${question.question_text}`);
        return;
      }
      
      if (value !== undefined && value !== null) {
        let answerText = '';
        if (Array.isArray(value)) {
          answerText = value.join(', ');
        } else if (typeof value === 'boolean') {
          answerText = value ? 'yes' : 'no';
        } else {
          answerText = String(value);
        }
        
        answers.push({
          question_id: question.id,
          answer_text: answerText
        });
      }
    }

    setSubmitting(true);
    try {
      const request: SubmitQuestionnaireRequest = {
        questionnaire_id: questionnaire.id,
        archive_id: selectedArchive,
        appointment_id: appointmentId,
        answers
      };

      const response = await questionnaireAPI.submitQuestionnaire(request);
      
      setResult({
        is_eligible: response.is_eligible,
        overall_risk: response.overall_risk,
        recommendation: response.recommendation
      });

      message.success('问卷提交成功');

      if (onComplete) {
        onComplete(response);
      }
    } catch (error: any) {
      message.error(error.response?.data?.detail || '提交问卷失败');
    } finally {
      setSubmitting(false);
    }
  };

  const handleBack = () => {
    if (onCancel) {
      onCancel();
    } else {
      navigate(-1);
    }
  };

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: '50px' }}>
        <Spin size="large" />
      </div>
    );
  }

  if (result) {
    return (
      <div style={{ maxWidth: 800, margin: '0 auto' }}>
        <Card>
          <div style={{ textAlign: 'center', marginBottom: 24 }}>
            {result.is_eligible ? (
              <CheckCircleOutlined style={{ fontSize: 64, color: '#52c41a' }} />
            ) : (
              <ExclamationCircleOutlined style={{ fontSize: 64, color: '#ff4d4f' }} />
            )}
          </div>

          <Title level={3} style={{ textAlign: 'center', marginBottom: 24 }}>
            {result.is_eligible ? '评估通过，可以接种' : '评估未通过，不建议接种'}
          </Title>

          <Card size="small" style={{ marginBottom: 16 }}>
            <Space>
              <Text strong>风险等级:</Text>
              <Tag color={getRiskColor(result.overall_risk)}>
                {getRiskText(result.overall_risk)}
              </Tag>
            </Space>
          </Card>

          {result.recommendation && (
            <Alert
              message="注意事项"
              description={result.recommendation}
              type={result.is_eligible ? 'warning' : 'error'}
              showIcon
              icon={<WarningOutlined />}
            />
          )}

          <Divider />

          <div style={{ textAlign: 'center' }}>
            <Space>
              <Button onClick={handleBack}>
                返回
              </Button>
              {result.is_eligible && (
                <Button type="primary" onClick={handleBack}>
                  继续预约
                </Button>
              )}
            </Space>
          </div>
        </Card>
      </div>
    );
  }

  if (!questionnaire) {
    return (
      <div style={{ maxWidth: 800, margin: '0 auto' }}>
        <Card>
          <Alert
            message="无需要填写的问卷"
            description={vaccine ? `该疫苗(${vaccine.name})无需填写接种禁忌自评问卷，可以直接预约` : '请先选择疫苗'}
            type="info"
            showIcon
            icon={<CheckCircleOutlined />}
          />
          <Divider />
          <div style={{ textAlign: 'center' }}>
            <Button onClick={handleBack}>返回</Button>
            {vaccine && (
              <Button type="primary" onClick={handleBack} style={{ marginLeft: 8 }}>
                直接预约
              </Button>
            )}
          </div>
        </Card>
      </div>
    );
  }

  const sortedQuestions = [...(questionnaire.questions || [])].sort((a, b) => a.order - b.order);

  return (
    <div style={{ maxWidth: 800, margin: '0 auto' }}>
      <Card
        title={
          <Space>
            <ClockCircleOutlined />
            <span>{questionnaire.name}</span>
          </Space>
        }
        extra={
          <Tag color="blue">
            {vaccine ? `疫苗: ${vaccine.name}` : '通用问卷'}
          </Tag>
        }
      >
        {questionnaire.description && (
          <Alert
            message="问卷说明"
            description={questionnaire.description}
            type="info"
            showIcon
            style={{ marginBottom: 24 }}
          />
        )}

        {!archiveId && (
          <Card size="small" style={{ marginBottom: 24 }}>
            <Form.Item
              label="选择接种档案"
              rules={[{ required: true, message: '请选择接种档案' }]}
            >
              <Radio.Group
                value={selectedArchive}
                onChange={(e) => setSelectedArchive(e.target.value)}
              >
                <Space direction="vertical">
                  {archives.map(archive => (
                    <Radio key={archive.id} value={archive.id}>
                      {archive.real_name} ({archive.id_card.slice(0, 6)}****{archive.id_card.slice(-4)})
                      {archive.is_primary && <Tag color="green">本人</Tag>}
                    </Radio>
                  ))}
                </Space>
              </Radio.Group>
            </Form.Item>
          </Card>
        )}

        <Form
          form={form}
          layout="vertical"
          onFinish={handleSubmit}
        >
          {sortedQuestions.map((question, index) => (
            <div key={question.id}>
              {index > 0 && <Divider />}
              
              <div style={{ marginBottom: 16 }}>
                <Text strong style={{ fontSize: 16 }}>
                  {index + 1}. {question.question_text}
                </Text>
                {question.is_required && <Text type="danger"> *</Text>}
                
                {question.is_contraindication && (
                  <Tag color="orange" style={{ marginLeft: 8 }}>
                    {getRiskText(question.risk_level)}
                  </Tag>
                )}
                
                {question.contraindication_note && (
                  <Text type="secondary" style={{ display: 'block', marginTop: 4, fontSize: 12 }}>
                    <WarningOutlined /> {question.contraindication_note}
                  </Text>
                )}
              </div>

              {renderQuestion(question)}
            </div>
          ))}

          <Divider />

          <Form.Item style={{ marginBottom: 0, textAlign: 'center' }}>
            <Space>
              <Button onClick={handleBack}>
                取消
              </Button>
              <Button type="primary" htmlType="submit" loading={submitting}>
                提交问卷
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Card>
    </div>
  );
};

export default QuestionnairePage;
