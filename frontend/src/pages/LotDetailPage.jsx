import React, { useEffect, useMemo, useState } from 'react'
import { useParams } from 'react-router-dom'
import {
  createDaily,
  createTask,
  fetchLot,
  fetchLotEvents,
  fetchLotStages,
  fetchLotTimeline,
  patchStage,
  postComment,
} from '../api'

export default function LotDetailPage() {
  const { id } = useParams()
  const [lot, setLot] = useState(null)
  const [tab, setTab] = useState('stages')
  const [timeline, setTimeline] = useState([])
  const [events, setEvents] = useState([])
  const [dailyForm, setDailyForm] = useState({ qty_good: 0, qty_scrap: 0 })
  const [taskForm, setTaskForm] = useState({ title: '', stage: '' })
  const [comment, setComment] = useState('')

  const refresh = () => fetchLot(id).then(setLot)

  useEffect(() => {
    refresh()
    fetchLotTimeline(id).then(setTimeline)
    fetchLotEvents(id).then(setEvents)
    fetchLotStages(id).then((stages) => setLot((prev) => (prev ? { ...prev, stages } : { stages })))
  }, [id])

  const machiningStage = useMemo(() => lot?.stages?.find((s) => s.key === 'machining'), [lot])

  const submitDaily = async () => {
    if (!machiningStage) return
    await createDaily(machiningStage.id, dailyForm)
    setDailyForm({ qty_good: 0, qty_scrap: 0 })
    refresh()
  }

  const updateStage = async (stageId, payload) => {
    await patchStage(stageId, payload)
    refresh()
  }

  const quickTask = async () => {
    if (!taskForm.title) return
    await createTask({ ...taskForm, lot: id, is_blocker: true })
    setTaskForm({ title: '', stage: '' })
    refresh()
  }

  const submitComment = async () => {
    if (!comment) return
    await postComment({ lot: id, body: comment })
    setComment('')
    fetchLotTimeline(id).then(setTimeline)
  }

  if (!lot) return <div>Loading...</div>

  return (
    <div>
      <div className="header">
        <div>
          <h2 style={{ margin: 0 }}>{lot.code}</h2>
          <div style={{ color: 'var(--muted)' }}>ETA {lot.eta_date || '—'} | Ext deadline {lot.external_deadline}</div>
        </div>
        <div className="badge" style={{ background: 'rgba(248,113,113,0.12)', color: '#fca5a5' }}>
          Risk {lot.risk_state}
        </div>
      </div>

      <div className="tabs">
        <button className={tab === 'stages' ? 'active' : ''} onClick={() => setTab('stages')}>
          Stages
        </button>
        <button className={tab === 'daily' ? 'active' : ''} onClick={() => setTab('daily')}>
          Daily output
        </button>
        <button className={tab === 'timeline' ? 'active' : ''} onClick={() => setTab('timeline')}>
          Tasks & Comments
        </button>
        <button className={tab === 'audit' ? 'active' : ''} onClick={() => setTab('audit')}>
          Audit
        </button>
      </div>

      {tab === 'stages' && (
        <div className="card">
          <div style={{ display: 'flex', gap: 12, marginBottom: 12 }}>
            <input
              placeholder="Quick blocker title"
              value={taskForm.title}
              onChange={(e) => setTaskForm({ ...taskForm, title: e.target.value })}
            />
            <select value={taskForm.stage} onChange={(e) => setTaskForm({ ...taskForm, stage: e.target.value })}>
              <option value="">Stage</option>
              {lot.stages?.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))}
            </select>
            <button className="btn" onClick={quickTask}>
              Create blocker task
            </button>
          </div>
          <table className="table">
            <thead>
              <tr>
                <th>Stage</th>
                <th>Status</th>
                <th>Owner</th>
                <th>ETA days</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {lot.stages?.map((stage) => (
                <tr key={stage.id}>
                  <td>{stage.name}</td>
                  <td>{stage.status}</td>
                  <td>{stage.owner_username || '—'}</td>
                  <td>{stage.plan_duration_days}</td>
                  <td style={{ display: 'flex', gap: 8 }}>
                    <button className="btn" style={{ padding: '6px 10px' }} onClick={() => updateStage(stage.id, { status: 'blocked' })}>
                      Blocked
                    </button>
                    <button className="btn" style={{ padding: '6px 10px' }} onClick={() => updateStage(stage.id, { status: 'done' })}>
                      Done
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'daily' && machiningStage && (
        <div className="card">
          <h3>Machining daily output</h3>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
            <div>
              <label>Qty good today</label>
              <input
                type="number"
                value={dailyForm.qty_good}
                onChange={(e) => setDailyForm({ ...dailyForm, qty_good: Number(e.target.value) })}
              />
            </div>
            <div>
              <label>Qty scrap</label>
              <input
                type="number"
                value={dailyForm.qty_scrap}
                onChange={(e) => setDailyForm({ ...dailyForm, qty_scrap: Number(e.target.value) })}
              />
            </div>
          </div>
          <button className="btn" onClick={submitDaily} style={{ marginTop: 12 }}>
            Save today
          </button>
        </div>
      )}

      {tab === 'timeline' && (
        <div className="card">
          <div style={{ marginBottom: 12 }}>
            <textarea placeholder="Quick comment" value={comment} onChange={(e) => setComment(e.target.value)} />
            <button className="btn" onClick={submitComment}>
              Post comment
            </button>
          </div>
          {timeline.map((item) => (
            <div key={`${item.type}-${item.id}`} style={{ padding: '10px 0', borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
              <div style={{ fontWeight: 700 }}>{item.type}</div>
              <div style={{ color: 'var(--muted)' }}>{item.created_at}</div>
              <div>{item.title || item.body}</div>
            </div>
          ))}
        </div>
      )}

      {tab === 'audit' && (
        <div className="card">
          {events.map((event) => (
            <div key={event.id} style={{ padding: '8px 0', borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
              <div style={{ fontWeight: 700 }}>{event.action}</div>
              <div style={{ color: 'var(--muted)' }}>{event.created_at}</div>
              <div style={{ fontSize: 12 }}>{JSON.stringify(event.metadata)}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
