import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'
import { analyzeDocument } from '../lib/demo'
import { Failure, Panel, StatusBadge } from './ui'

const categoryLabels: Record<string, string> = {
  staff: 'Nhân sự',
  personnel: 'Nhân sự',
  equipment: 'Thiết bị',
  similar_contracts: 'Hợp đồng tương tự',
  experience: 'Kinh nghiệm hoặc hợp đồng tương tự',
  certificates: 'Chứng chỉ',
  certification: 'Chứng chỉ',
  financial: 'Tài chính',
  deadline: 'Thời hạn',
}

export function Documents() {
  const [file, setFile] = useState<File | null>(null)
  const [query, setQuery] = useState('')
  const [selection, setSelection] = useState<{ id: string; page: number } | null>(null)
  const analysis = useMutation({
    mutationFn: ({ file, query }: { file: File | null; query: string }) => analyzeDocument(file, query),
  })
  const result = analysis.data
  const pageNumber = result && selection?.id === result.document_id ? selection.page :
    result?.pages[0]?.page_number
  const page = result?.pages.find((item) => item.page_number === pageNumber)

  function selectPage(number: number) {
    if (result) setSelection({ id: result.document_id, page: number })
  }

  return <div className="stack">
    <Panel title="Phân tích hồ sơ PDF">
      <form className="document-form" aria-busy={analysis.isPending} onSubmit={(event) => {
        event.preventDefault()
        if (file) analysis.mutate({ file, query: query.trim() })
      }}>
        <div className="document-fields">
          <label className="field" htmlFor="document-file">Chọn hồ sơ PDF
            <input id="document-file" type="file" accept=".pdf,application/pdf"
              disabled={analysis.isPending} onChange={(event) => setFile(event.target.files?.[0] ?? null)} />
          </label>
          <label className="field" htmlFor="evidence-query">Từ khóa cần tìm
            <input id="evidence-query" type="search" value={query} maxLength={200}
              disabled={analysis.isPending} placeholder="Ví dụ: hợp đồng tương tự"
              onChange={(event) => setQuery(event.target.value)} />
          </label>
        </div>
        <div className="form-actions">
          <button type="submit" disabled={!file || analysis.isPending}>Phân tích hồ sơ</button>
          <button className="secondary" type="button" disabled={analysis.isPending}
            onClick={() => analysis.mutate({ file: null, query: query.trim() })}>Phân tích PDF mẫu</button>
          <a className="text-link" href="/api/v1/demo/documents/sample" download="bidnexus-mau.pdf">Tải PDF mẫu</a>
        </div>
        <p className="muted">PDF tối đa 5 MiB. Chỉ dùng hồ sơ thử nghiệm. Điều khoản gợi ý cần xác minh.</p>
        {analysis.isPending && <p role="status">Đang đọc PDF và định vị bằng chứng…</p>}
        {analysis.isError && <Failure message={analysis.error.message} />}
      </form>
    </Panel>
    {!result && !analysis.isPending && !analysis.isError &&
      <div className="empty-state">Chọn PDF hoặc mở hồ sơ mẫu để xem bằng chứng theo trang.</div>}
    {result && <div className="evidence-grid">
      <Panel title="Điều khoản và bằng chứng" action={<StatusBadge status="UNVERIFIED" />}>
        <div className="panel-body stack">
          {result.needs_ocr && <p className="notice">Có trang không đọc được văn bản. Cần OCR hoặc kiểm tra bản gốc.</p>}
          <div className="document-meta">
            <span>{result.synthetic ? 'PDF mẫu giả lập' : 'PDF tải lên'} • Phiên bản {result.version}</span>
            <details><summary>Dấu vân tay tài liệu</summary><code>{result.file_hash}</code></details>
          </div>
          {result.suggestions.length === 0 && <p className="muted">Chưa tìm thấy điều khoản theo từ khóa.</p>}
          <ul className="evidence-list">
            {result.suggestions.map((suggestion, index) => <li key={suggestion.evidence.chunk_id + index}>
              <button className="evidence-link" type="button" onClick={() => selectPage(suggestion.evidence.page_number)}>
                <strong>{categoryLabels[suggestion.category] ?? suggestion.category}</strong>
                <span>Trang {suggestion.evidence.page_number}</span>
              </button>
              <p>{suggestion.evidence.excerpt}</p>
            </li>)}
          </ul>
          {result.matches.length > 0 && <details className="document-meta">
            <summary>Đoạn khớp truy vấn ({result.matches.length})</summary>
            <ul className="evidence-list">{result.matches.map((match) => <li key={match.chunk_id}>
              <button className="text-link" type="button" onClick={() => selectPage(match.page_number)}>
                Mở trang {match.page_number}
              </button>
              <p>{match.text}</p>
            </li>)}</ul>
          </details>}
        </div>
      </Panel>
      <Panel title="Văn bản trang nguồn" action={page ? <label className="page-selector" htmlFor="source-page">
        Trang <select id="source-page" value={page.page_number}
          onChange={(event) => selectPage(Number(event.target.value))}>
          {result.pages.map((item) => <option key={item.page_number}>{item.page_number}</option>)}
        </select>
      </label> : undefined}>
        <div className="panel-body">
          {page ? <div className="page-text" data-testid="source-page-text">
            {page.text || (page.needs_ocr ? 'Trang này cần OCR.' : 'Trang này không có văn bản.')}
          </div> : <p className="muted">Không có trang nguồn.</p>}
        </div>
      </Panel>
    </div>}
  </div>
}
