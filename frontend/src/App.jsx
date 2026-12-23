import { useEffect, useState } from 'react'

const PRIORITY = {
  low: { label: 'Низкий', color: '#64748b' },
  medium: { label: 'Средний', color: '#38bdf8' },
  high: { label: 'Высокий', color: '#f59e0b' },
  critical: { label: 'Критичный', color: '#f87171' },
}

async function api(path, options) {
  const res = await fetch(path, { headers: { 'Content-Type': 'application/json' }, ...options })
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}

export default function App() {
  const [tasks, setTasks] = useState([])
  const [stats, setStats] = useState(null)
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [loading, setLoading] = useState(false)

  async function refresh() {
    const q = statusFilter ? `?status=${encodeURIComponent(statusFilter)}` : ''
    const [t, s] = await Promise.all([api(`/api/tasks${q}`), api('/api/stats')])
    setTasks(t)
    setStats(s)
  }

  useEffect(() => { refresh() }, [statusFilter])

  async function create(e) {
    e.preventDefault()
    if (!title.trim() || loading) return
    setLoading(true)
    try {
      await api('/api/tasks', {
        method: 'POST',
        body: JSON.stringify({ title, description, auto_analyze: true }),
      })
      setTitle('')
      setDescription('')
      await refresh()
    } finally {
      setLoading(false)
    }
  }

  async function decompose(taskId) {
    await api(`/api/tasks/${taskId}/decompose`, { method: 'POST' })
    refresh()
  }
  async function toggle(subtaskId, done) {
    await api(`/api/subtasks/${subtaskId}`, { method: 'PATCH', body: JSON.stringify({ done }) })
    refresh()
  }
  async function move(taskId, status) {
    await api(`/api/tasks/${taskId}`, { method: 'PATCH', body: JSON.stringify({ status }) })
    refresh()
  }
  async function remove(taskId) {
    await api(`/api/tasks/${taskId}`, { method: 'DELETE' })
    refresh()
  }

  return (
    <div className="app">
      <header>
        <div>
          <h1>AI Task Manager</h1>
          <p>Разбивайте задачи, расставляйте приоритеты и отслеживайте прогресс</p>
        </div>
        <div className="stats">
          {stats && <span>Всего: {stats.total} · В работе: {stats.by_status.in_progress} · Готово: {stats.by_status.done}</span>}
        </div>
      </header>

      <form className="create" onSubmit={create}>
        <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Новая задача…" maxLength={200} />
        <textarea value={description} onChange={(e) => setDescription(e.target.value)} placeholder="Описание (необязательно): контекст, шаги, дедлайн…" rows={2} />
        <button type="submit" disabled={loading || !title.trim()}>{loading ? 'Анализ...' : 'Создать с AI-анализом'}</button>
      </form>

      <div className="filters">
        {['', 'todo', 'in_progress', 'done'].map((s) => (
          <button key={s} className={statusFilter === s ? 'active' : ''} onClick={() => setStatusFilter(s)}>
            {{ '': 'Все', todo: 'К выполнению', in_progress: 'В работе', done: 'Готово' }[s]}
          </button>
        ))}
      </div>

      <main className="tasks">
        {tasks.length === 0 && <p className="empty">Пока нет задач. Создайте первую 👆</p>}
        {tasks.map((task) => (
          <article key={task.id} className={`task ${task.status}`}>
            <div className="task-head">
              <div>
                <h3>{task.title}</h3>
                <div className="badges">
                  <span className="badge" style={{ background: PRIORITY[task.priority]?.color || '#64748b' }}>
                    {PRIORITY[task.priority]?.label || task.priority}
                  </span>
                  {task.estimated_hours && <span className="badge muted">~{task.estimated_hours} ч</span>}
                </div>
              </div>
              <button className="danger" onClick={() => remove(task.id)}>×</button>
            </div>
            {task.description && <p className="desc">{task.description}</p>}

            <div className="subtasks">
              {task.subtasks.map((s) => (
                <label key={s.id} className={s.done ? 'done' : ''}>
                  <input type="checkbox" checked={s.done} onChange={(e) => toggle(s.id, e.target.checked)} />
                  <span>{s.title}</span>
                </label>
              ))}
            </div>

            <div className="actions">
              <button onClick={() => decompose(task.id)}>✨ AI-разбор</button>
              {task.status !== 'in_progress' && <button onClick={() => move(task.id, 'in_progress')}>В работу</button>}
              {task.status !== 'done' && <button onClick={() => move(task.id, 'done')}>Готово</button>}
              {task.status !== 'todo' && <button onClick={() => move(task.id, 'todo')}>Назад</button>}
            </div>
          </article>
        ))}
      </main>
    </div>
  )
}
