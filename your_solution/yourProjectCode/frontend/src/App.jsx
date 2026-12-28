import { useEffect, useState } from 'react'
import {
  Plane, Wallet, CalendarDays, Users, ShieldCheck,
  Workflow, MapPin, Play, Clock, AlertTriangle,
  CheckCircle2, XCircle, Download, Hotel, ArrowRight,
  LayoutDashboard, ListChecks, RefreshCw,
} from 'lucide-react'

import './App.css'

const scenarioNames = {
  s1: 'Getting started',
  s2: 'Busy weekend',
  s3: 'The fine print',
  s4: 'Management requirements',
}

const destinationNames = {
  ETH: 'Eilat',
  ATH: 'Athens',
  LON: 'London',
}

const agentNames = {
  travel_agent: 'Travel Agent',
  logistics: 'Logistics',
  itinerary: 'Itinerary',
  budget: 'Budget',
  compliance: 'Compliance',
}

const relaxationNames = {
  abroad_only: 'Allow a domestic destination',
  passport: 'Resolve passport validity before travel',
  budget: 'Authorize a higher budget',
  everyone_travels: 'Change group participation',
}

const money = value =>
  new Intl.NumberFormat('en-IL', {
    style: 'currency',
    currency: 'ILS',
    maximumFractionDigits: 0,
  }).format(value ?? 0)

async function request(url, options) {
  const response = await fetch(url, options)

  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(error.detail || `Request failed: ${response.status}`)
  }

  return response.json()
}

function downloadJson(filename, content) {
  const blob = new Blob(
    [JSON.stringify(content, null, 2)],
    { type: 'application/json' },
  )
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')

  link.href = url
  link.download = filename
  link.click()

  URL.revokeObjectURL(url)
}

function Status({ value }) {
  return (
    <span className={`status status-${value}`}>
      {value.replaceAll('_', ' ')}
    </span>
  )
}

function Metric({ icon: Icon, label, value, detail, tone = '' }) {
  return (
    <div className="metric">
      <div className={`metric-icon ${tone}`}>
        <Icon size={20} />
      </div>
      <span className="muted">{label}</span>
      <strong>{value}</strong>
      <small>{detail}</small>
    </div>
  )
}

function AgentPipeline({ trace }) {
  return (
    <section className="panel">
      <div className="section-heading">
        <div>
          <h2>Agent execution</h2>
          <p>Recorded decisions from the workflow.</p>
        </div>
        <Workflow size={21} />
      </div>

      <div className="pipeline">
        {Object.entries(agentNames).map(([id, name]) => {
          const events = trace.filter(event => event.agent === id)
          const last = events.at(-1)

          return (
            <div className="agent-card" key={id}>
              <span className="agent-icon">
                <CheckCircle2 size={20} />
              </span>
              <strong>{name}</strong>
              <small>{events.length} events</small>
              <Status value={last?.action || 'pending'} />
            </div>
          )
        })}
      </div>
    </section>
  )
}

function BudgetPanel({ candidate, scenario, report }) {
  const budget = candidate.budget
  const remaining = scenario.group_budget_ils - budget.total

  return (
    <section className="panel">
      <div className="section-heading">
        <div>
          <h2>Budget analysis</h2>
          <p>Calculated using the original dataset.</p>
        </div>
        <Wallet size={21} />
      </div>

      <div className="budget-total">
        <strong>{money(budget.total)}</strong>
        <span>of {money(scenario.group_budget_ils)}</span>
      </div>

      <div className="progress-track">
        <div
          className={`progress-fill ${remaining < 0 ? 'over' : ''}`}
          style={{
            width: `${Math.min(
              100,
              budget.total / scenario.group_budget_ils * 100,
            )}%`,
          }}
        />
      </div>

      <div className="budget-remaining">
        Remaining: <strong>{money(remaining)}</strong>
      </div>

      <div className="budget-categories">
        {Object.entries(budget.by_category || {}).map(
          ([category, amount]) => (
            <div className="data-row" key={category}>
              <span>{category.replaceAll('_', ' ')}</span>
              <strong>{money(amount)}</strong>
            </div>
          ),
        )}
      </div>

      {report?.per_traveler && (
        <>
          <h3 className="subheading">Cost per traveler</h3>

          {Object.entries(report.per_traveler).map(([id, amount]) => {
            const traveler = scenario.travelers.find(t => t.id === id)

            return (
              <div className="data-row" key={id}>
                <span>
                  {traveler?.name || id}
                  {traveler?.personal_budget_ils != null && (
                    <small className="traveler-limit">
                      Limit: {money(traveler.personal_budget_ils)}
                    </small>
                  )}
                </span>
                <strong>{money(amount)}</strong>
              </div>
            )
          })}
        </>
      )}
    </section>
  )
}

function Itinerary({ candidate, catalog, scenario }) {
  const travelerName = id =>
    scenario.travelers.find(t => t.id === id)?.name || id

  const activityMap = Object.fromEntries(
    catalog.activities.map(item => [item.id, item]),
  )

  return (
    <section className="panel">
      <div className="section-heading">
        <div>
          <h2>Daily itinerary</h2>
          <p>Personalized activities and schedules.</p>
        </div>
        <CalendarDays size={21} />
      </div>

      {candidate.days.map((day, index) => (
        <div className="day-card" key={day.date}>
          <div className="day-heading">
            <span className="day-number">Day {index + 1}</span>
            <span>{day.date}</span>
          </div>

          {day.items.length === 0 && (
            <p className="muted">Free time / travel day</p>
          )}

          {day.items.map((item, i) => {
            const activity = activityMap[item.activity_id]

            return (
              <div className="activity" key={`${item.activity_id}-${i}`}>
                <div className="activity-time">
                  <Clock size={14} />
                  {item.start}–{item.end}
                </div>

                <div className="activity-details">
                  <strong dir="auto">
                    {activity?.name || item.activity_id}
                  </strong>

                  <div className="traveler-tags">
                    {item.traveler_ids.map(id => (
                      <span key={id}>{travelerName(id)}</span>
                    ))}
                  </div>

                  <small>{activity?.category}</small>
                </div>
              </div>
            )
          })}
        </div>
      ))}
    </section>
  )
}

function Bookings({ candidate, catalog, scenario }) {
  const names = ids => ids.map(id =>
    scenario.travelers.find(t => t.id === id)?.name || id
  ).join(', ')

  return (
    <section className="panel">
      <div className="section-heading">
        <div>
          <h2>Travel arrangements</h2>
          <p>Transportation and accommodation.</p>
        </div>
        <Plane size={21} />
      </div>

      {candidate.transport.map((booking, index) => {
        const item = catalog.transport.find(
          t => t.id === booking.transport_id,
        )

        return (
          <div className="booking" key={index}>
            <Plane size={19} />
            <div>
              <strong dir="auto">
                {item?.name || booking.transport_id}
              </strong>

              <p>
                {booking.date} · {item?.depart}–{item?.arrive}
              </p>

              <small dir="auto">
                {names(booking.traveler_ids)}
              </small>
            </div>
          </div>
        )
      })}

      {candidate.lodging.map((booking, index) => {
        const hotel = catalog.hotels.find(
          h => h.id === booking.hotel_id,
        )

        return (
          <div className="booking" key={`hotel-${index}`}>
            <Hotel size={19} />
            <div>
              <strong dir="auto">
                {hotel?.name || booking.hotel_id}
              </strong>

              {booking.rooms.map((room, i) => (
                <p key={i}>
                  {room.room_type}: {names(room.traveler_ids)}
                </p>
              ))}
            </div>
          </div>
        )
      })}
    </section>
  )
}

function TracePanel({ trace, filename }) {
  const [filter, setFilter] = useState('all')

  const events = filter === 'all'
    ? trace
    : trace.filter(event => event.action === filter)

  return (
    <section className="panel">
      <div className="section-heading">
        <div>
          <h2>Execution trace</h2>
          <p>{trace.length} recorded workflow events</p>
        </div>

        <button
          className="secondary-button"
          onClick={() => downloadJson(filename, trace)}
        >
          <Download size={16} /> JSON
        </button>
      </div>

      <div className="trace-filters">
        {['all', 'propose', 'veto', 'revise', 'approve', 'escalate']
          .map(action => (
            <button
              key={action}
              className={filter === action ? 'active' : ''}
              onClick={() => setFilter(action)}
            >
              {action}
            </button>
          ))}
      </div>

      {events.length === 0 && (
        <p className="muted">No matching events.</p>
      )}

      <div className="timeline">
        {events.map(event => (
          <div className="timeline-event" key={event.step}>
            <div className={`timeline-dot dot-${event.action}`}>
              {event.step}
            </div>
            <div className="timeline-content">
              <div className="timeline-heading">
                <strong>{agentNames[event.agent] || event.agent}</strong>
                <Status value={event.action} />
                <small>Round {event.round}</small>
              </div>

              <p dir="auto">{event.summary}</p>
            </div>
          </div>
        ))}
      </div>
    </section>
  )
}

function Tradeoffs({ candidate }) {
  return (
    <section className="panel">
      <div className="section-heading">
        <div>
          <h2>Decisions and tradeoffs</h2>
          <p>Explanations of planning compromises.</p>
        </div>
        <ListChecks size={21} />
      </div>

      {candidate.tradeoffs.map((item, index) => (
        <div className="tradeoff-card" key={index} dir="rtl">
          <strong>{item.issue}</strong>
          <p>{item.decision}</p>
          <small>{item.reason}</small>
        </div>
      ))}
    </section>
  )
}

function App() {
  const [scenarios, setScenarios] = useState([])
  const [selected, setSelected] = useState('s2')
  const [data, setData] = useState(null)

  const [error, setError] = useState('')
  const [view, setView] = useState('overview')
  const [alternativeIndex, setAlternativeIndex] = useState(0)

  const [decision, setDecision] = useState({ status: 'pending' })
  const [acknowledged, setAcknowledged] = useState(false)
  const [saving, setSaving] = useState(false)

  const [job, setJob] = useState(null)
  const [starting, setStarting] = useState(false)
  const [showLive, setShowLive] = useState(false)

  const running = starting || job?.status === 'running'

  useEffect(() => {
    request('/api/scenarios')
      .then(result => setScenarios(result.scenarios))
      .catch(error => setError(error.message))
  }, [])

  useEffect(() => {
    const controller = new AbortController()

    Promise.all([
      request(`/api/scenarios/${selected}`, {
        signal: controller.signal,
      }),
      request(`/api/scenarios/${selected}/decision`, {
        signal: controller.signal,
      }),
    ])
     .then(([result, humanDecision]) => {
  setData(result)
  setDecision(humanDecision)

  if (
    humanDecision.status === 'conditionally_selected' &&
    Number.isInteger(humanDecision.alternative_index)
  ) {
    setAlternativeIndex(humanDecision.alternative_index)
  }
      })
      .catch(error => {
        if (error.name !== 'AbortError') {
          setError(error.message)
        }
      })

    return () => controller.abort()
  }, [selected])

  const runId = job?.id
  const runStatus = job?.status

  useEffect(() => {
    if (!runId || runStatus !== 'running') return

    let cancelled = false
    let timer

    async function poll() {
      try {
        const result = await request(`/api/runs/${runId}`)

        if (cancelled) return

        setJob(result)

        if (result.status === 'completed') {
          setShowLive(true)
          setAlternativeIndex(0)
          setView('overview')
        } else if (result.status === 'running') {
          timer = setTimeout(poll, 2000)
        }
      } catch (error) {
        if (!cancelled) {
          setError(error.message)
          timer = setTimeout(poll, 5000)
        }
      }
    }

    poll()

    return () => {
      cancelled = true
      clearTimeout(timer)
    }
  }, [runId, runStatus])

  function selectScenario(id) {
    if (id === selected) return

    setSelected(id)
    setData(null)
    setError('')
    setView('overview')
    setAlternativeIndex(0)
    setAcknowledged(false)
    setShowLive(false)
  }

  async function runScenario() {
    if (!window.confirm(
      'Run a new AI planning workflow? This uses Claude API credits.',
    )) return

    setStarting(true)
    setError('')

    try {
      const result = await request(
        `/api/runs/${selected}`,
        { method: 'POST' },
      )

      setJob({
        id: result.run_id,
        scenario_id: selected,
        status: 'running',
        log: '',
      })

      setView('trace')
    } catch (error) {
      setError(error.message)
    } finally {
      setStarting(false)
    }
  }

  async function recordDecision(index) {
    setSaving(true)
    setError('')

    try {
      const result = await request(
        `/api/scenarios/${selected}/decision`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            alternative_index: index,
            acknowledge_conditions: acknowledged,
          }),
        },
      )

      setDecision(result)
      setAcknowledged(false)
    } catch (error) {
      setError(error.message)
    } finally {
      setSaving(false)
    }
  }

  const live = showLive
    && job?.status === 'completed'
    && job.scenario_id === selected

  const plan = live ? job.plan : data?.plan
  const trace = live ? job.trace : data?.trace || []

  const infeasible = plan?.status === 'infeasible'

  const candidate = infeasible
    ? plan.alternatives[alternativeIndex] || plan.alternatives[0]
    : plan

  const report = live
    ? null
    : data?.reports[infeasible ? alternativeIndex : 0]?.financial_report

  const scenario = data?.scenario

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon"><Plane size={24} /></div>
          <div>
            <strong>TripAgent AI</strong>
            <small>Travel intelligence</small>
          </div>
        </div>

        <div className="sidebar-label">Scenarios</div>

        <nav className="scenario-nav">
          {scenarios.map(item => (
            <button
              key={item.id}
              disabled={running}
              onClick={() => selectScenario(item.id)}
              className={`scenario-button ${
                selected === item.id ? 'selected' : ''
              }`}
            >
              <span className="scenario-id">
                {item.id.toUpperCase()}
              </span>

              <span>
                <strong>{scenarioNames[item.id]}</strong>
                <small>{item.status}</small>
              </span>
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <Workflow size={20} />
          <div>
            <strong>5-agent architecture</strong>
            <small>Claude · LangGraph</small>
          </div>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <h1>Travel planning workspace</h1>
            <p>Explore validated plans and agent decisions.</p>
          </div>

          <div className="topbar-actions">
            <span className="connection">
              <span className={data ? 'online-dot' : 'offline-dot'} />
              {data ? 'API connected' : 'Connecting'}
            </span>

            <button
              className="primary-button"
              onClick={runScenario}
              disabled={running || !data}
            >
              {running ? <RefreshCw size={17} /> : <Play size={17} />}
              {running ? 'Running...' : 'Run scenario'}
            </button>
          </div>
        </header>

        {error && (
          <div className="alert error">
            <AlertTriangle size={20} />
            {error}
            <button onClick={() => setError('')}><XCircle /></button>
          </div>
        )}

        {!data ? (
          <section className="panel loading-panel">
            {error ? 'Unable to load scenario.' : 'Loading scenario...'}
            <button
              className="secondary-button"
              onClick={() => window.location.reload()}
            >
              Reload
            </button>
          </section>
        ) : (
          <>
            <section className={`hero ${infeasible ? 'hero-warning' : ''}`}>
              <div>
                <div className="hero-meta">
                  <span>{selected.toUpperCase()}</span>
                  <Status value={plan.status} />
                  <span>{live ? 'Live run result' : 'Saved result'}</span>
                </div>

                <h2>
                  {infeasible
                    ? 'A decision is required'
                    : `Your trip to ${destinationNames[plan.destination]}`}
                </h2>

                <p>
                  {scenario.trip.start_date} — {scenario.trip.end_date}
                  {' · '}
                  {scenario.travelers.length} travelers
                </p>

                <p dir="auto" className="scenario-story">
                  {scenario.story}
                </p>
              </div>

              <div className="hero-visual">
                {infeasible
                  ? <AlertTriangle size={88} />
                  : <Plane size={88} />}
              </div>
            </section>

            {job?.scenario_id === selected && (
              <section className="panel run-panel">
                <div className="section-heading">
                  <div>
                    <h2>New workflow execution</h2>
                    <Status value={job.status} />
                  </div>

                  {job.status === 'completed' && (
                    <button
                      className="secondary-button"
                      onClick={() => {
                        setShowLive(!showLive)
                        setAlternativeIndex(0)
                      }}
                    >
                      {showLive ? 'View saved result' : 'View live result'}
                    </button>
                  )}
                </div>

                {(job.status === 'running' || job.status === 'failed') && (
                  <pre className="live-log">
                    {job.log || 'Starting planner...'}
                  </pre>
                )}
              </section>
            )}

            {infeasible && (
              <section className="panel approval-panel">
                <div className="section-heading">
                  <div>
                    <h2>Human-in-the-loop</h2>
                    <p>Strict constraints cannot all be satisfied.</p>
                  </div>
                  <AlertTriangle size={24} />
                </div>

                <div className="constraint-list" dir="rtl">
                  {plan.violated_constraints.map((reason, i) => (
                    <p key={i}>{reason}</p>
                  ))}
                </div>

                <h3 dir="rtl">{plan.question_for_human}</h3>

                <div className="alternative-grid">
                  {plan.alternatives.map((alternative, index) => (
                    <button
                      key={index}
                      className={`alternative ${
                        alternativeIndex === index ? 'active' : ''
                      }`}
                      onClick={() => {
                        setAlternativeIndex(index)
                        setAcknowledged(false)
                      }}
                    >
                      <MapPin size={23} />
                      <strong>
                        {destinationNames[alternative.destination]}
                      </strong>
                      <span>{money(alternative.budget.total)}</span>
                      <small>
                        {alternative.relaxes.map(
                          item => relaxationNames[item],
                        ).join(', ')}
                      </small>
                      {alternativeIndex === index && (
                        <CheckCircle2 size={19} />
                      )}
                    </button>
                  ))}
                </div>

                {!live ? (
                  <div className="decision-controls">
                    {decision.status !== 'pending' && (
                      <div className="decision-record">
                        <CheckCircle2 size={19} />
                        Recorded decision: {
                          decision.status === 'rejected'
                            ? 'Both alternatives rejected'
                            : `${destinationNames[decision.destination]} selected conditionally`
                        }
                      </div>
                    )}

                    <label className="acknowledge">
                      <input
                        type="checkbox"
                        checked={acknowledged}
                        onChange={e => setAcknowledged(e.target.checked)}
                      />
                      I acknowledge the conditions of this alternative.
                    </label>

                    <div className="decision-buttons">
                      <button
                        className="primary-button"
                        disabled={!acknowledged || saving}
                        onClick={() => recordDecision(alternativeIndex)}
                      >
                        Select conditional alternative <ArrowRight size={17} />
                      </button>

                      <button
                        className="secondary-button"
                        disabled={saving}
                        onClick={() => recordDecision(null)}
                      >
                        Reject both
                      </button>
                    </div>
                  </div>
                ) : (
                  <p className="muted">
                    Live alternatives can be reviewed here.
                    Decision recording is enabled for saved results.
                  </p>
                )}
              </section>
            )}

            <div className="metrics-grid">
              <Metric
                icon={Wallet}
                label="Total cost"
                value={money(candidate.budget.total)}
                detail={`Limit: ${money(scenario.group_budget_ils)}`}
              />
              <Metric
                icon={Users}
                label="Travelers"
                value={candidate.traveler_ids.length}
                detail="Included in this plan"
              />
              <Metric
                icon={CalendarDays}
                label="Trip duration"
                value={`${candidate.days.length} days`}
                detail="Daily schedule"
              />
              <Metric
                icon={ShieldCheck}
                label="Validation"
                value={live || data.validation.passed ? 'Passed' : 'Failed'}
                detail={infeasible ? 'Conditional alternatives' : 'Hard constraints'}
                tone="green"
              />
            </div>

            <div className="tabs">
              {[
                ['overview', 'Overview', LayoutDashboard],
                ['trace', 'Execution trace', Workflow],
                ['tradeoffs', 'Tradeoffs', ListChecks],
              ].map(([id, label, Icon]) => (
                <button
                  key={id}
                  className={view === id ? 'active' : ''}
                  onClick={() => setView(id)}
                >
                  <Icon size={17} /> {label}
                </button>
              ))}

              <button
                className="download-button"
                onClick={() => downloadJson(
                  `trip_plan_${selected}.json`, plan,
                )}
              >
                <Download size={17} /> Export plan
              </button>
            </div>

            {view === 'overview' && (
              <>
                <AgentPipeline trace={trace} />

                <div className="content-grid">
                  <Itinerary
                    candidate={candidate}
                    catalog={data.catalog}
                    scenario={scenario}
                  />

                  <div className="stacked-panels">
                    <BudgetPanel
                      candidate={candidate}
                      scenario={scenario}
                      report={report}
                    />

                    <Bookings
                      candidate={candidate}
                      catalog={data.catalog}
                      scenario={scenario}
                    />
                  </div>
                </div>
              </>
            )}

            {view === 'trace' && (
              <TracePanel
                trace={trace}
                filename={`trace_${selected}.json`}
              />
            )}

            {view === 'tradeoffs' && (
              <Tradeoffs candidate={candidate} />
            )}

            <footer className="main-footer">
              TripAgent AI · Academy Quest 2 · Fictional travel dataset
            </footer>
          </>
        )}
      </main>
    </div>
  )
}

export default App