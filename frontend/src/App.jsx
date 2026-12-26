import { useEffect, useState } from 'react'
import {
  checkHealth,
  uploadProject,
  startWorkflow,
  reportDownloadUrl,
} from './api'
import './App.css'

function Metric({ label, value }) {
  return (
    <div className="metric">
      <span>{label}</span>
      <strong>{value ?? '—'}</strong>
    </div>
  )
}

function App() {
  const [health, setHealth] = useState('Checking')
  const [file, setFile] = useState(null)
  const [project, setProject] = useState(null)
  const [result, setResult] = useState(null)
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    checkHealth()
      .then(() => setHealth('Connected'))
      .catch(() => setHealth('Disconnected'))
  }, [])

  async function handleUpload() {
    if (!file) return

    setError('')
    setBusy('Uploading project')
    setProject(null)
    setResult(null)

    try {
      const data = await uploadProject(file)
      setProject(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy('')
    }
  }

  async function handleRun() {
    if (!project?.project_path) return

    setBusy('Running AI testing workflow')
    setError('')
    setResult(null)

    try {
      const data = await startWorkflow(project.project_path)
      setResult(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy('')
    }
  }

  const report = result?.report
  const summary = report?.summary
  const tests = result?.test_result?.test_cases ?? []
  const diagnoses = result?.debugging_history ?? []
  const repairs = result?.repair_history ?? []

  const agents = [
    {
      name: 'Planner',
      description: 'Analyze source code',
      state: result?.planning_result?.llm_analysis ? 'Completed' : 'Not run',
    },
    {
      name: 'Test Writer',
      description: 'Generate test cases',
      state: result?.test_result?.status === 'tests_generated'
        ? 'Completed'
        : result?.test_result ? 'Failed' : 'Not run',
    },
    {
      name: 'Executor',
      description: 'Run isolated tests',
      state: result?.execution_result?.status ?? 'Not run',
    },
    {
      name: 'Debugger',
      description: 'Diagnose failed tests',
      state: diagnoses.length
        ? diagnoses.at(-1).result?.status ?? 'Attempted'
        : result?.execution_result?.passed ? 'Not needed' : 'Not run',
    },
    {
      name: 'Repairer',
      description: 'Apply and validate repairs',
      state: repairs.some(item => item.accepted)
        ? 'Repair accepted'
        : repairs.length ? 'Attempted' : 'Not run',
    },
  ]

  return (
    <div className="dashboard">

      <aside className="sidebar">
        <div className="brand">
          <span className="brand-icon">M</span>
          <div>
            <strong>MultiAgent</strong>
            <small>Software testing</small>
          </div>
        </div>

        <nav className="navigation">
          <a href="#project">Project</a>
          <a href="#agents">AI agents</a>
          <a href="#results">Test results</a>
          <a href="#reports">Reports</a>
        </nav>

        <div className="sidebar-status">
          <span className={`status-dot ${health === 'Connected' ? 'online' : ''}`} />
          {health === 'Connected' ? 'Backend connected' : health}
        </div>
      </aside>

      <main className="main-content">

        <header className="page-header">
          <div>
            <h1>Testing workspace</h1>
            <p>Automated software testing, debugging and repair.</p>
          </div>
          <span className="health-badge">{health}</span>
        </header>

        {error && <div className="error-message" role="alert">{error}</div>}

        <section className="panel" id="project">
          <h2>Project setup</h2>

          <div className="upload-area">
            <label htmlFor="project-file">Choose your project ZIP file</label>
            <input
              id="project-file"
              type="file"
              accept=".zip"
              disabled={Boolean(busy)}
              onChange={event => {
                setFile(event.target.files?.[0] ?? null)
                setProject(null)
                setResult(null)
                setError('')
              }}
            />
            <small>Python or static HTML, CSS and JavaScript. Max 50 MB.</small>
          </div>

          <div className="actions">
            <button
              className="secondary-button"
              disabled={!file || Boolean(busy)}
              onClick={handleUpload}
            >
              Upload project
            </button>

            <button
              className="primary-button"
              disabled={!project?.project_path || Boolean(busy)}
              onClick={handleRun}
            >
              {result ? 'Run workflow again' : 'Start AI workflow'}
            </button>
          </div>

          {project && (
            <p className="project-info">
              Project uploaded: {project.total_files} files
            </p>
          )}

          {busy && (
            <div className="running-status" role="status">
              {busy}. Please wait...
            </div>
          )}
        </section>

        <section className="panel" id="agents">
          <h2>Agent workflow</h2>

          <div className="agent-grid">
            {agents.map((agent, index) => (
              <article className="agent-card" key={agent.name}>
                <span className="agent-number">{index + 1}</span>
                <h3>{agent.name}</h3>
                <p>{agent.description}</p>
                <span className="agent-state">{agent.state}</span>
              </article>
            ))}
          </div>
        </section>

        <section className="panel" id="results">
          <div className="section-header">
            <h2>Test results</h2>
            <span className="result-status">
              {result?.status ?? 'Awaiting workflow'}
            </span>
          </div>

          {result?.test_result?.error && (
            <div className="error-message" role="alert">
              <strong>Test generation failed:</strong>
              {' '}{String(result.test_result.error)}
            </div>
          )}

          <div className="metrics-grid">
            <Metric label="Tests generated" value={summary?.total_tests_planned ?? result?.test_result?.total_tests} />
            <Metric label="Tests passed" value={summary?.final_tests?.passed} />
            <Metric label="Tests failed" value={summary?.final_tests?.failed} />
            <Metric label="Accepted repairs" value={summary?.accepted_repairs} />
          </div>

          {summary?.initial_tests && summary?.final_tests && (
            <div className="comparison">
              <div>
                <h3>Before repair</h3>
                <p>{summary.initial_tests.passed} passed</p>
                <p>{summary.initial_tests.failed} failed</p>
              </div>
              <div>
                <h3>After repair</h3>
                <p>{summary.final_tests.passed} passed</p>
                <p>{summary.final_tests.failed} failed</p>
              </div>
            </div>
          )}

          {tests.length > 0 && (
            <div className="table-container">
              <table>
                <thead>
                  <tr>
                    <th>Test case</th>
                    <th>Type</th>
                    <th>Expected result</th>
                  </tr>
                </thead>
                <tbody>
                  {tests.map(test => (
                    <tr key={test.name}>
                      <td>{test.name}</td>
                      <td>{test.type}</td>
                      <td>{test.expected_result}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {diagnoses.flatMap(item => item.result?.root_causes ?? []).map((cause, index) => (
            <article className="diagnosis" key={index}>
              <h3>{cause.file ?? 'Diagnosis'}</h3>
              <p>{cause.possible_cause}</p>
              <small>{cause.suggestion}</small>
            </article>
          ))}

          {repairs.flatMap(item => item.result?.repairs ?? []).map((repair, index) => (
            <article className="repair-card" key={index}>
              <h3>{repair.file.split(/[\\/]/).pop()}</h3>
              {(repair.changes ?? []).map((change, i) => (
                <p key={i}>{change}</p>
              ))}
            </article>
          ))}

          {result?.execution_result?.stdout && (
            <details className="logs">
              <summary>Execution logs</summary>
              <pre>{result.execution_result.stdout}</pre>
            </details>
          )}
        </section>

        <section className="panel" id="reports">
          <h2>Workflow report</h2>

          {report?.report_id ? (
            <>
              <p>Report saved successfully.</p>
              <a
                className="download-button"
                href={reportDownloadUrl(report.report_id)}
              >
                Download JSON report
              </a>
            </>
          ) : (
            <p>{report?.error ?? 'Complete a workflow to generate a report.'}</p>
          )}
        </section>

      </main>
    </div>
  )
}

export default App
