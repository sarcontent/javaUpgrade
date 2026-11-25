import { useState, useRef } from 'react'

export default function FileUpload({ onFile }) {
  const [dragging, setDragging] = useState(false)
  const [fileName, setFileName] = useState(null)
  const inputRef = useRef()

  const handle = file => {
    if (!file) return
    setFileName(file.name)
    onFile(file)
  }

  return (
    <div
      className={`border-2 border-dashed rounded-xl p-10 text-center cursor-pointer transition-all
        ${dragging ? 'border-orange-400 bg-orange-500/10' : 'border-gray-700 hover:border-gray-500 bg-gray-900'}`}
      onClick={() => inputRef.current.click()}
      onDragOver={e => { e.preventDefault(); setDragging(true) }}
      onDragLeave={() => setDragging(false)}
      onDrop={e => { e.preventDefault(); setDragging(false); handle(e.dataTransfer.files[0]) }}
    >
      <input ref={inputRef} type="file" accept=".zip" className="hidden"
        onChange={e => handle(e.target.files[0])} />
      <div className="text-4xl mb-3">📦</div>
      {fileName ? (
        <p className="text-orange-400 font-medium">{fileName}</p>
      ) : (
        <>
          <p className="text-gray-300 font-medium">Drop your Java project ZIP here</p>
          <p className="text-gray-500 text-sm mt-1">or click to browse</p>
        </>
      )}
    </div>
  )
}
