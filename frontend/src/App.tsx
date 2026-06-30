import { Routes, Route } from 'react-router-dom'
import Layout from './components/Layout'
import MetricsDashboard from './components/MetricsDashboard'
import SubmitRequest from './components/SubmitRequest'
import PendingReview from './components/PendingReview'
import UploadDocuments from './components/UploadDocuments'

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Layout />}>
        <Route index element={<MetricsDashboard />} />
        <Route path="submit" element={<SubmitRequest />} />
        <Route path="pending" element={<PendingReview />} />
        <Route path="upload" element={<UploadDocuments />} />
      </Route>
    </Routes>
  )
}
