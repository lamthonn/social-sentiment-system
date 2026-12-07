import { useEffect, useState } from 'react'
import { Card, Col, Empty, Row, Statistic, Tag, Typography } from 'antd'
import { api, type Dataset, type PipelineRunInfo } from './api'
import { RUN_STATUS, fmtTime } from './ui'

const { Text } = Typography

const num = (info: Record<string, unknown>, key: string) => (typeof info[key] === 'number' ? (info[key] as number) : 0)

/** Kết quả lượt làm sạch gần nhất (đọc từ lịch sử pipeline_runs). `runId` đổi thì tải lại. */
export default function CleanResultCard({ runId, dataset = 'train' }: { runId?: number; dataset?: Dataset }) {
  const [run, setRun] = useState<PipelineRunInfo | null | undefined>(undefined)

  useEffect(() => {
    let alive = true
    api.pipelineRuns(1, 'clean', dataset)
      .then((r) => { if (alive) setRun(r.items.find((x) => x.step === 'clean' && x.status !== 'running') ?? null) })
      .catch(() => { if (alive) setRun(null) })
    return () => { alive = false }
  }, [runId, dataset])

  const info = run && typeof run.info === 'object' && run.info ? run.info : {}
  const processed = run?.records_in ?? 0
  const pct = (n: number) => (processed ? ` (${Math.round((n / processed) * 100)}%)` : '')
  const spam = num(info, 'spam'), dup = num(info, 'duplicate'), other = num(info, 'lang_other'), unk = num(info, 'lang_unk')
  const stats: { title: string; value: number; suffix?: string }[] = run ? [
    { title: 'Đã làm sạch trong lượt này', value: processed },
    { title: 'Còn dùng được (không spam, không trùng)', value: run.records_out },
    { title: 'Spam', value: spam, suffix: pct(spam) },
    { title: 'Trùng lặp', value: dup, suffix: pct(dup) },
    { title: 'Tiếng Việt', value: num(info, 'lang_vi') },
    { title: 'Không phải tiếng Việt', value: other, suffix: pct(other) },
    { title: 'Quá ngắn, chưa rõ ngôn ngữ', value: unk },
    { title: 'Chỗ đã che SĐT/email/@tên', value: num(info, 'pii_masked') },
    { title: 'Có hashtag', value: num(info, 'with_hashtags') },
  ] : []
  const stale = num(info, 'recleaned_old_version')

  return (
    <Card title="Kết quả làm sạch" size="small" loading={run === undefined}
      extra={run ? <Text type="secondary">Lượt #{run.id} · {fmtTime(run.started_at)} · {run.triggered_by}{' '}
        <Tag color={RUN_STATUS[run.status]?.color}>{RUN_STATUS[run.status]?.label ?? run.status}</Tag></Text> : null}>
      {!run ? <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="Chưa có lượt làm sạch nào. Bấm “Làm sạch dữ liệu”." /> : (
        <>
          <Row gutter={[16, 16]}>
            {stats.map((s) => (
              <Col key={s.title} xs={12} md={8} lg={6}>
                <Statistic title={s.title} value={s.value} suffix={s.suffix ? <Text type="secondary" style={{ fontSize: 13 }}>{s.suffix}</Text> : null} />
              </Col>
            ))}
          </Row>
          {stale > 0 && (
            <Text type="secondary" style={{ display: 'block', marginTop: 12 }}>
              Có {stale} bài được làm sạch lại vì bản cũ thuộc phiên bản làm sạch khác.
            </Text>
          )}
          {run.status === 'failed' && <Text type="danger" style={{ display: 'block', marginTop: 12 }}>Lượt này lỗi, xem chi tiết ở bảng Lịch sử chạy.</Text>}
          <Text type="secondary" style={{ display: 'block', marginTop: 12 }}>
            Số liệu tính trên các bài xử lý trong lượt này. Dữ liệu thô vẫn giữ nguyên; bài spam và trùng bị loại khỏi huấn luyện và dự đoán.
          </Text>
        </>
      )}
    </Card>
  )
}
