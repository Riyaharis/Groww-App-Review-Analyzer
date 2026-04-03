import { useState } from 'react'

const ACCEPTED_EXTENSIONS = ['.csv', '.json']

/**
 * UploadReviews — file picker + week-window selector.
 *
 * Props:
 *   onSubmit(file: File, weeks: number) — called when the form is submitted
 *   isLoading: boolean — disables the button while a run is in progress
 */
export default function UploadReviews({ onSubmit, isLoading = false }) {
  const [file, setFile] = useState(null)
  const [weeks, setWeeks] = useState(10)
  const [error, setError] = useState(null)

  function handleFileChange(e) {
    const selected = e.target.files?.[0]
    if (!selected) {
      setFile(null)
      return
    }

    const ext = selected.name.slice(selected.name.lastIndexOf('.')).toLowerCase()
    if (!ACCEPTED_EXTENSIONS.includes(ext)) {
      setError(`Invalid file type "${ext}". Please upload a .csv or .json file.`)
      setFile(null)
      e.target.value = ''
      return
    }

    setError(null)
    setFile(selected)
  }

  function handleSubmit(e) {
    e.preventDefault()

    if (!file) {
      setError('Please select a reviews file.')
      return
    }

    setError(null)
    onSubmit(file, weeks)
  }

  return (
    <div className="max-w-lg mx-auto p-6 bg-white rounded-xl shadow">
      <h2 className="text-2xl font-bold mb-6 text-gray-800">Upload Reviews</h2>

      <form onSubmit={handleSubmit} noValidate>
        <div className="mb-4">
          <label htmlFor="reviews-file" className="block text-sm font-medium text-gray-700 mb-1">
            Reviews File (.csv or .json)
          </label>
          <input
            id="reviews-file"
            type="file"
            accept=".csv,.json"
            onChange={handleFileChange}
            className="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4
                       file:rounded file:border-0 file:text-sm file:font-semibold
                       file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100"
            aria-label="Select reviews file"
          />
        </div>

        <div className="mb-6">
          <label htmlFor="weeks-selector" className="block text-sm font-medium text-gray-700 mb-1">
            Review Window: <span className="font-bold">{weeks} weeks</span>
          </label>
          <input
            id="weeks-selector"
            type="range"
            min={8}
            max={12}
            value={weeks}
            onChange={(e) => setWeeks(Number(e.target.value))}
            className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer"
            aria-label="Week window selector"
          />
          <div className="flex justify-between text-xs text-gray-500 mt-1">
            <span>8 weeks</span>
            <span>12 weeks</span>
          </div>
        </div>

        {error && (
          <div role="alert" className="mb-4 p-3 bg-red-50 border border-red-200 rounded text-red-700 text-sm">
            {error}
          </div>
        )}

        <button
          type="submit"
          disabled={isLoading || !file}
          className="w-full py-2 px-4 bg-blue-600 text-white font-semibold rounded-lg
                     hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed
                     transition-colors"
        >
          {isLoading ? 'Running…' : 'Run Analysis'}
        </button>
      </form>
    </div>
  )
}
