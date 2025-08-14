import React, { useState, useEffect } from 'react';

const ScreenshotUploader = () => {
  const [infraFile, setInfraFile] = useState(null);
  const [systemFile, setSystemFile] = useState(null);
  const [customDate, setCustomDate] = useState(new Date().toISOString().split('T')[0]);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadStatus, setUploadStatus] = useState('');
  const [sendEmail, setSendEmail] = useState(false);
  const [emailConfig, setEmailConfig] = useState(null);
  const [showEmailTest, setShowEmailTest] = useState(false);
  const [analysisResults, setAnalysisResults] = useState(null); // Add this state

  // Fetch email configuration on component mount
  useEffect(() => {
    fetchEmailConfig();
  }, []);

  const fetchEmailConfig = async () => {
    try {
      const response = await fetch('http://localhost:8000/email_config/');
      if (response.ok) {
        const config = await response.json();
        setEmailConfig(config);
      }
    } catch (error) {
      console.error('Failed to fetch email config:', error);
    }
  };

  const testEmail = async () => {
    try {
      setShowEmailTest(true);
      const response = await fetch('http://localhost:8000/test_email/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      
      const result = await response.json();
      if (result.success) {
        setUploadStatus('Test email sent successfully!');
      } else {
        setUploadStatus('Test email failed: ' + result.message);
      }
    } catch (error) {
      setUploadStatus('Test email error: ' + error.message);
    } finally {
      setShowEmailTest(false);
    }
  };

  const handleFileChange = (type, event) => {
    const file = event.target.files[0];
    if (file) {
      if (type === 'infra') {
        setInfraFile(file);
      } else {
        setSystemFile(file);
      }
    }
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    
    if (!infraFile || !systemFile) {
      setUploadStatus('Please select both Infrastructure and System screenshots');
      return;
    }

    setIsUploading(true);
    setUploadStatus('Uploading and processing screenshots...');
    setAnalysisResults(null); // Reset previous results

    try {
      const formData = new FormData();
      formData.append('infra_screenshot', infraFile);
      formData.append('system_screenshot', systemFile);
      formData.append('date', customDate);
      formData.append('enable_llm_analysis', 'true');
      formData.append('enable_multi_widget', 'true');

      const response = await fetch('http://localhost:8000/upload/', {
        method: 'POST',
        body: formData,
      });

      if (response.ok) {
        const data = await response.json();
        setUploadStatus('Screenshots processed successfully!');
        setAnalysisResults(data); // Store the full response
        
        // Reset form
        setInfraFile(null);
        setSystemFile(null);
        setCustomDate(new Date().toISOString().split('T')[0]);
        document.getElementById('infra-upload').value = '';
        document.getElementById('system-upload').value = '';
      } else {
        const errorData = await response.json();
        setUploadStatus(`Upload failed: ${errorData.detail || 'Unknown error'}`);
        setAnalysisResults(null);
      }
    } catch (error) {
      setUploadStatus(`Upload failed: ${error.message}`);
      setAnalysisResults(null);
    } finally {
      setIsUploading(false);
    }
  };

  // Replace DownloadSection with a version that matches the new backend response
  const DownloadSection = ({ results }) => {
    if (!results) return null;

    const { success, excel_download_url, processing_results, error } = results;

    return (
      <div className="bg-white rounded-lg shadow-sm border border-green-200 p-6 mt-6">
        <div className="flex items-center space-x-2 mb-4">
          <svg className="h-6 w-6 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          <h3 className="text-lg font-medium text-green-800">Processing Complete!</h3>
        </div>

        {/* Processing Results */}
        <div className="bg-green-50 rounded-lg p-4 mb-4">
          <h4 className="font-medium text-green-800 mb-2">📊 Processing Results</h4>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
            {processing_results && Object.entries(processing_results).map(([key, val]) => (
              <div key={key} className="text-green-700">
                <span className="font-medium">{key.charAt(0).toUpperCase() + key.slice(1)} Widgets Detected:</span> {val.widgets_detected || 0}
                {typeof val.widgets_with_data !== 'undefined' && (
                  <span className="ml-2">(With Data: {val.widgets_with_data})</span>
                )}
              </div>
            ))}
          </div>
        </div>

        {/* Download Button or Error */}
        <div className="space-y-3">
          <h4 className="font-medium text-gray-900">📥 Download Report</h4>
          {success && excel_download_url ? (
            <a
              href={`http://localhost:8000${excel_download_url}`}
              download
              className="flex items-center justify-center px-4 py-3 bg-green-600 text-white rounded-lg hover:bg-green-700 transition-colors duration-200 space-x-2"
            >
              <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
              <span className="font-medium">Download Excel Report</span>
            </a>
          ) : (
            <div className="flex items-center justify-center px-4 py-3 bg-red-600 text-white rounded-lg space-x-2">
              <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v3.75m-9.303 3.376c-.866 1.5.217 3.374 1.948 3.374h14.71c1.73 0 2.813-1.874 1.948-3.374L13.949 3.378c-.866-1.5-3.032-1.5-3.898 0L2.697 16.126zM12 15.75h.007v.008H12v-.008z" />
              </svg>
              <span className="font-medium">
                {error ? `Excel Generation Failed: ${error}` : 'Excel Generation Failed'}
              </span>
            </div>
          )}
        </div>
      </div>
    );
  };

  const FileUploadCard = ({ title, type, file, icon }) => (
    <div className="bg-white rounded-lg border-2 border-dashed border-gray-300 hover:border-grafana-orange transition-colors duration-200">
      <div className="p-6">
        <div className="text-center">
          <div className="mx-auto h-12 w-12 text-gray-400 mb-4">
            {icon}
          </div>
          <h3 className="text-lg font-medium text-gray-900 mb-2">{title}</h3>
          <label
            htmlFor={`${type}-upload`}
            className="cursor-pointer inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-grafana-orange hover:bg-orange-600 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-grafana-orange transition-colors duration-200"
          >
            Choose File
          </label>
          <input
            id={`${type}-upload`}
            type="file"
            accept="image/*"
            onChange={(e) => handleFileChange(type, e)}
            className="hidden"
          />
          {file && (
            <div className="mt-3 p-3 bg-gray-50 rounded-md">
              <p className="text-sm text-gray-600 font-medium">Selected file:</p>
              <p className="text-sm text-gray-900 truncate">{file.name}</p>
              <p className="text-xs text-gray-500">
                {(file.size / (1024 * 1024)).toFixed(2)} MB
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );

  const ServerIcon = () => (
    <svg fill="none" stroke="currentColor" viewBox="0 0 24 24" className="w-full h-full">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 12h14M5 12a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v4a2 2 0 01-2 2M5 12a2 2 0 00-2 2v4a2 2 0 002 2h14a2 2 0 002-2v-4a2 2 0 00-2-2m-2-4h.01M17 16h.01" />
    </svg>
  );

  const ChartIcon = () => (
    <svg fill="none" stroke="currentColor" viewBox="0 0 24 24" className="w-full h-full">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
    </svg>
  );

  return (
    <div className="min-h-screen bg-gray-50 py-8 px-4">
      <div className="max-w-4xl mx-auto">
        <form onSubmit={handleSubmit} className="space-y-6">
          {/* File Upload Cards */}
          <div className="grid md:grid-cols-2 gap-6">
            <FileUploadCard
              title="Infrastructure Screenshot"
              type="infra"
              file={infraFile}
              icon={<ServerIcon />}
            />
            <FileUploadCard
              title="System Screenshot"
              type="system"
              file={systemFile}
              icon={<ChartIcon />}
            />
          </div>

          {/* Date Input */}
          <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
            <div className="flex items-center space-x-4">
              <div className="flex-shrink-0">
                <svg className="h-6 w-6 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
                </svg>
              </div>
              <div className="flex-1">
                <label htmlFor="date" className="block text-sm font-medium text-gray-700 mb-1">
                  Screenshot Date (Optional)
                </label>
                <input
                  type="date"
                  id="date"
                  value={customDate}
                  onChange={(e) => setCustomDate(e.target.value)}
                  className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-grafana-orange focus:border-grafana-orange sm:text-sm"
                />
                <p className="mt-1 text-xs text-gray-500">
                  Defaults to today's date if not specified
                </p>
              </div>
            </div>
          </div>

          {/* Submit Button and Status */}
          <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
            <div className="flex flex-col items-center space-y-4">
              <button
                type="submit"
                disabled={isUploading || !infraFile || !systemFile}
                className={`w-full md:w-auto px-8 py-3 text-base font-medium rounded-md transition-all duration-200 ${
                  isUploading || !infraFile || !systemFile
                    ? 'bg-gray-300 text-gray-500 cursor-not-allowed'
                    : 'bg-grafana-blue text-white hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-grafana-blue transform hover:scale-105'
                }`}
              >
                {isUploading ? (
                  <div className="flex items-center space-x-2">
                    <div className="animate-spin rounded-full h-4 w-4 border-2 border-white border-t-transparent"></div>
                    <span>Processing Screenshots & Generating Reports...</span>
                  </div>
                ) : (
                  'Upload & Analyze Screenshots'
                )}
              </button>

              {uploadStatus && (
                <div className={`text-center p-3 rounded-md w-full ${
                  uploadStatus.includes('successfully') 
                    ? 'bg-green-50 text-green-800 border border-green-200' 
                    : uploadStatus.includes('failed') || uploadStatus.includes('Please select')
                    ? 'bg-red-50 text-red-800 border border-red-200'
                    : 'bg-blue-50 text-blue-800 border border-blue-200'
                }`}>
                  {uploadStatus}
                </div>
              )}
            </div>
          </div>

          {/* Results Section */}
          {analysisResults && <DownloadSection results={analysisResults} />}

          {/* Upload Requirements */}
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
            <div className="flex">
              <div className="flex-shrink-0">
                <svg className="h-5 w-5 text-blue-400" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clipRule="evenodd" />
                </svg>
              </div>
              <div className="ml-3">
                <h3 className="text-sm font-medium text-blue-800">Upload Requirements</h3>
                <div className="mt-2 text-sm text-blue-700">
                  <ul className="list-disc list-inside space-y-1">
                    <li>Both Infrastructure and System screenshots are required</li>
                    <li>Supported formats: PNG, JPG, JPEG, GIF</li>
                    <li>Maximum file size: 10MB per image</li>
                    <li>Date defaults to today if not specified</li>
                  </ul>
                </div>
              </div>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
};

export default ScreenshotUploader;
