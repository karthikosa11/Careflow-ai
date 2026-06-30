import { useEffect, useRef, useState } from 'react'
import axios from 'axios'
import {
  Upload, FileText, Trash2, CloudUpload, CheckCircle,
} from 'lucide-react'
import type { Document } from '../types'

export default function UploadDocuments() {
  const [documents, setDocuments] = useState<Document[]>([])
  const [loading, setLoading] = useState(true)
  const [uploading, setUploading] = useState(false)
  const [dragOver, setDragOver] = useState(false)
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [toast, setToast] = useState<{ message: string; type: 'success' | 'error' } | null>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)

  function showToast(message: string, type: 'success' | 'error' = 'success') {
    setToast({ message, type })
    setTimeout(() => setToast(null), 3500)
  }

  async function loadDocuments() {
    try {
      const res = await axios.get<Document[]>('/api/documents')
      setDocuments(res.data)
    } catch {
      // No documents yet is fine
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { loadDocuments() }, [])

  function handleDrop(e: React.DragEvent) {
    e.preventDefault()
    setDragOver(false)
    const file = e.dataTransfer.files[0]
    if (file) setSelectedFile(file)
  }

  function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0]
    if (file) setSelectedFile(file)
  }

  async function handleUpload() {
    if (!selectedFile) return

    setUploading(true)
    const formData = new FormData()
    formData.append('file', selectedFile)

    try {
      const res = await axios.post('/api/upload-doc', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      showToast(res.data.message || 'Document indexed successfully')
      setSelectedFile(null)
      if (fileInputRef.current) fileInputRef.current.value = ''
      await loadDocuments()
    } catch (err: unknown) {
      const msg = axios.isAxiosError(err)
        ? err.response?.data?.detail || 'Upload failed'
        : 'Upload failed'
      showToast(msg, 'error')
    } finally {
      setUploading(false)
    }
  }

  function formatBytes(bytes: number) {
    return bytes < 1024 ? `${bytes}B` : `${(bytes / 1024).toFixed(1)}KB`
  }

  function getFileIcon(filename: string) {
    const ext = filename.split('.').pop()?.toLowerCase()
    return ext === 'pdf' ? '📄' : ext === 'docx' ? '📝' : '📃'
  }

  return (
    <div className="max-w-2xl space-y-6">
      {/* Toast */}
      {toast && (
        <div
          className={`fixed top-4 right-4 z-50 px-4 py-3 rounded-lg shadow-lg text-sm font-medium text-white ${
            toast.type === 'success' ? 'bg-green-600' : 'bg-red-600'
          }`}
        >
          {toast.message}
        </div>
      )}

      <div>
        <h2 className="text-2xl font-bold text-gray-900">Upload Documents</h2>
        <p className="text-gray-500 text-sm mt-1">
          Add policy documents to the knowledge base for AI-powered Q&amp;A.
        </p>
      </div>

      {/* Drop zone */}
      <div
        onDragOver={e => { e.preventDefault(); setDragOver(true) }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
        onClick={() => fileInputRef.current?.click()}
        className={`card cursor-pointer border-2 border-dashed transition-colors text-center py-12 ${
          dragOver
            ? 'border-blue-400 bg-blue-50'
            : selectedFile
            ? 'border-green-400 bg-green-50'
            : 'border-gray-300 hover:border-blue-300 hover:bg-blue-50/50'
        }`}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".txt,.pdf,.docx"
          onChange={handleFileChange}
          className="hidden"
        />
        {selectedFile ? (
          <div className="space-y-2">
            <CheckCircle className="w-10 h-10 text-green-500 mx-auto" />
            <p className="text-green-700 font-semibold">{selectedFile.name}</p>
            <p className="text-green-500 text-sm">{formatBytes(selectedFile.size)} — Ready to upload</p>
          </div>
        ) : (
          <div className="space-y-2">
            <CloudUpload className="w-10 h-10 text-gray-400 mx-auto" />
            <p className="text-gray-600 font-medium">Drop a file here, or click to browse</p>
            <p className="text-gray-400 text-sm">Supports .txt, .pdf, .docx</p>
          </div>
        )}
      </div>

      {/* Upload button */}
      {selectedFile && (
        <button
          onClick={handleUpload}
          disabled={uploading}
          className="btn-primary w-full justify-center py-2.5"
        >
          {uploading ? (
            <>
              <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white" />
              Indexing document...
            </>
          ) : (
            <>
              <Upload className="w-4 h-4" />
              Upload to Knowledge Base
            </>
          )}
        </button>
      )}

      {/* Document list */}
      <div className="card">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-base font-semibold text-gray-900">Indexed Documents</h3>
          <span className="badge bg-blue-100 text-blue-800">
            {documents.length} document{documents.length !== 1 ? 's' : ''}
          </span>
        </div>

        {loading ? (
          <div className="py-8 text-center text-gray-400 text-sm">Loading...</div>
        ) : documents.length === 0 ? (
          <div className="py-8 text-center">
            <FileText className="w-8 h-8 text-gray-300 mx-auto mb-2" />
            <p className="text-gray-400 text-sm">No documents indexed yet.</p>
            <p className="text-gray-300 text-xs mt-1">
              The 3 sample policy docs (hr_policy.txt, clinical_sop.txt, compliance_guide.txt) are auto-indexed on startup.
            </p>
          </div>
        ) : (
          <div className="divide-y divide-gray-100">
            {documents.map(doc => (
              <div key={doc.id} className="py-3 flex items-center justify-between gap-4">
                <div className="flex items-center gap-3">
                  <span className="text-xl">{getFileIcon(doc.filename)}</span>
                  <div>
                    <p className="text-sm font-medium text-gray-800">{doc.filename}</p>
                    <p className="text-xs text-gray-400">
                      {doc.chunk_count} chunks · indexed {new Date(doc.indexed_at).toLocaleDateString()}
                    </p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
