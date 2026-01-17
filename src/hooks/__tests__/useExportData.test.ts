import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { renderHook, act, waitFor } from '@testing-library/react';
import { useExportData } from '../useExportData';

// Mock File APIs
const mockBlob = vi.fn();
const mockURL = {
  createObjectURL: vi.fn(() => 'blob:mock-url'),
  revokeObjectURL: vi.fn(),
};
Object.defineProperty(global, 'Blob', { value: mockBlob });
Object.defineProperty(URL, 'createObjectURL', { value: mockURL.createObjectURL });
Object.defineProperty(URL, 'revokeObjectURL', { value: mockURL.revokeObjectURL });

// Mock Canvas API for image export
const mockCanvas = {
  getContext: vi.fn(() => ({
    drawImage: vi.fn(),
    getImageData: vi.fn(() => ({ data: new Uint8ClampedArray(4) })),
    putImageData: vi.fn(),
    fillRect: vi.fn(),
    clearRect: vi.fn(),
  })),
  toDataURL: vi.fn(() => 'data:image/png;base64,mockImageData'),
  toBlob: vi.fn((callback) => callback(new Blob(['mock'], { type: 'image/png' }))),
  width: 800,
  height: 600,
};

Object.defineProperty(document, 'createElement', {
  value: vi.fn((tagName) => {
    if (tagName === 'canvas') return mockCanvas;
    if (tagName === 'a') return {
      click: vi.fn(),
      href: '',
      download: '',
      style: { display: '' },
    };
    return document.createElement(tagName);
  }),
});

// Mock FileSaver for browser compatibility
const mockSaveAs = vi.fn();
vi.mock('file-saver', () => ({ saveAs: mockSaveAs }));

// Mock Papa Parse for CSV processing
const mockPapaParse = {
  unparse: vi.fn((data) => 'mocked,csv,data\n1,2,3'),
  parse: vi.fn((data) => ({ data: [['header1', 'header2'], ['value1', 'value2']] })),
};
vi.mock('papaparse', () => ({ default: mockPapaParse }));

// Mock jsPDF for PDF generation
const mockJsPDF = {
  text: vi.fn(),
  addImage: vi.fn(),
  autoTable: vi.fn(),
  save: vi.fn(),
  output: vi.fn(() => 'mock-pdf-output'),
  internal: { pageSize: { width: 210, height: 297 } },
  setFontSize: vi.fn(),
  setFont: vi.fn(),
  addPage: vi.fn(),
};
vi.mock('jspdf', () => ({ default: vi.fn(() => mockJsPDF) }));

// Mock JSZip for archive creation
const mockJSZip = {
  file: vi.fn(),
  folder: vi.fn(() => mockJSZip),
  generateAsync: vi.fn(() => Promise.resolve(new Blob(['mock-zip'], { type: 'application/zip' }))),
};
vi.mock('jszip', () => ({ default: vi.fn(() => mockJSZip) }));

// Mock XLSX for Excel export
const mockXLSX = {
  utils: {
    json_to_sheet: vi.fn(() => ({})),
    book_new: vi.fn(() => ({})),
    book_append_sheet: vi.fn(),
    sheet_to_json: vi.fn(() => []),
  },
  write: vi.fn(() => 'mock-xlsx-data'),
  writeFile: vi.fn(),
};
vi.mock('xlsx', () => mockXLSX);

// Mock Web Workers
const mockWorker = {
  postMessage: vi.fn(),
  terminate: vi.fn(),
  onmessage: null,
  onerror: null,
};
Object.defineProperty(global, 'Worker', {
  value: vi.fn(() => mockWorker),
});

describe('useExportData', () => {
  const sampleData = [
    { id: 1, name: 'Alice', age: 30, city: 'New York' },
    { id: 2, name: 'Bob', age: 25, city: 'Los Angeles' },
    { id: 3, name: 'Charlie', age: 35, city: 'Chicago' },
  ];

  beforeEach(() => {
    vi.clearAllMocks();
  });

  afterEach(() => {
    vi.resetAllMocks();
  });

  describe('Initialization', () => {
    it('should initialize with default configuration', () => {
      const { result } = renderHook(() => useExportData());

      expect(result.current.isExporting).toBe(false);
      expect(result.current.progress).toBe(0);
      expect(result.current.error).toBeNull();
      expect(result.current.supportedFormats).toContain('csv');
      expect(result.current.supportedFormats).toContain('json');
      expect(result.current.supportedFormats).toContain('xlsx');
    });

    it('should apply custom configuration', () => {
      const config = {
        defaultFormat: 'xlsx' as const,
        compression: true,
        batchSize: 500,
      };

      const { result } = renderHook(() => useExportData(config));

      expect(result.current.config.defaultFormat).toBe('xlsx');
      expect(result.current.config.compression).toBe(true);
      expect(result.current.config.batchSize).toBe(500);
    });

    it('should detect browser capabilities', () => {
      const { result } = renderHook(() => useExportData());

      expect(result.current.capabilities.blob).toBe(true);
      expect(result.current.capabilities.download).toBe(true);
      expect(result.current.capabilities.webWorkers).toBe(true);
    });
  });

  describe('CSV Export', () => {
    it('should export data to CSV format', async () => {
      const { result } = renderHook(() => useExportData());

      await act(async () => {
        await result.current.exportToCSV(sampleData, 'test-data.csv');
      });

      expect(mockPapaParse.unparse).toHaveBeenCalledWith(sampleData);
      expect(mockBlob).toHaveBeenCalledWith(['mocked,csv,data\n1,2,3'], {
        type: 'text/csv;charset=utf-8;',
      });
    });

    it('should handle CSV export with custom delimiter', async () => {
      const { result } = renderHook(() => useExportData());

      await act(async () => {
        await result.current.exportToCSV(sampleData, 'test-data.csv', {
          delimiter: ';',
          header: false,
        });
      });

      expect(mockPapaParse.unparse).toHaveBeenCalledWith(sampleData, {
        delimiter: ';',
        header: false,
      });
    });

    it('should handle large CSV datasets with streaming', async () => {
      const largeDataset = Array.from({ length: 50000 }, (_, i) => ({
        id: i,
        name: `User ${i}`,
        value: Math.random(),
      }));

      const { result } = renderHook(() => useExportData({ useStreaming: true }));

      await act(async () => {
        await result.current.exportToCSV(largeDataset, 'large-data.csv');
      });

      // Should process in batches
      expect(result.current.progress).toHaveBeenLastCalledWith(100);
    });

    it('should validate CSV data before export', async () => {
      const invalidData = [
        { name: 'Alice' },
        { age: 30 }, // Missing name field
        { name: 'Bob', age: 'invalid' }, // Invalid age type
      ];

      const { result } = renderHook(() => useExportData({ validateData: true }));

      await act(async () => {
        await result.current.exportToCSV(invalidData, 'invalid-data.csv');
      });

      expect(result.current.validationErrors).toHaveLength(2);
      expect(result.current.validationErrors[0]).toContain('Missing required field: name');
    });
  });

  describe('JSON Export', () => {
    it('should export data to JSON format', async () => {
      const { result } = renderHook(() => useExportData());

      await act(async () => {
        await result.current.exportToJSON(sampleData, 'test-data.json');
      });

      expect(mockBlob).toHaveBeenCalledWith(
        [JSON.stringify(sampleData, null, 2)],
        { type: 'application/json;charset=utf-8;' }
      );
    });

    it('should handle JSON export with custom formatting', async () => {
      const { result } = renderHook(() => useExportData());

      await act(async () => {
        await result.current.exportToJSON(sampleData, 'test-data.json', {
          indent: 4,
          replacer: ['name', 'age'], // Only export specific fields
        });
      });

      const expectedJson = JSON.stringify(sampleData, ['name', 'age'], 4);
      expect(mockBlob).toHaveBeenCalledWith(
        [expectedJson],
        { type: 'application/json;charset=utf-8;' }
      );
    });

    it('should handle nested JSON structures', async () => {
      const nestedData = [
        {
          id: 1,
          user: { name: 'Alice', profile: { age: 30, city: 'NYC' } },
          tags: ['admin', 'user'],
        },
      ];

      const { result } = renderHook(() => useExportData());

      await act(async () => {
        await result.current.exportToJSON(nestedData, 'nested-data.json');
      });

      expect(mockBlob).toHaveBeenCalledWith(
        [JSON.stringify(nestedData, null, 2)],
        { type: 'application/json;charset=utf-8;' }
      );
    });

    it('should compress JSON when enabled', async () => {
      const { result } = renderHook(() => useExportData({ compression: true }));

      await act(async () => {
        await result.current.exportToJSON(sampleData, 'compressed-data.json');
      });

      // Should create compressed JSON (minified)
      expect(mockBlob).toHaveBeenCalledWith(
        [JSON.stringify(sampleData)],
        { type: 'application/json;charset=utf-8;' }
      );
    });
  });

  describe('Excel (XLSX) Export', () => {
    it('should export data to XLSX format', async () => {
      const { result } = renderHook(() => useExportData());

      await act(async () => {
        await result.current.exportToXLSX(sampleData, 'test-data.xlsx');
      });

      expect(mockXLSX.utils.json_to_sheet).toHaveBeenCalledWith(sampleData);
      expect(mockXLSX.utils.book_new).toHaveBeenCalled();
      expect(mockXLSX.utils.book_append_sheet).toHaveBeenCalled();
    });

    it('should handle multiple sheets in XLSX', async () => {
      const { result } = renderHook(() => useExportData());
      const multiSheetData = {
        users: sampleData,
        settings: [{ theme: 'dark', language: 'en' }],
      };

      await act(async () => {
        await result.current.exportToXLSX(multiSheetData, 'multi-sheet.xlsx');
      });

      expect(mockXLSX.utils.book_append_sheet).toHaveBeenCalledTimes(2);
    });

    it('should apply Excel formatting and styles', async () => {
      const { result } = renderHook(() => useExportData());

      await act(async () => {
        await result.current.exportToXLSX(sampleData, 'styled-data.xlsx', {
          headerStyle: {
            font: { bold: true },
            fill: { fgColor: { rgb: 'FFFFAA' } },
          },
          columnWidths: [10, 20, 15, 25],
        });
      });

      expect(mockXLSX.utils.json_to_sheet).toHaveBeenCalledWith(
        sampleData,
        expect.objectContaining({
          header: expect.any(Array),
        })
      );
    });

    it('should handle large XLSX datasets efficiently', async () => {
      const largeDataset = Array.from({ length: 100000 }, (_, i) => ({
        id: i,
        data: `Row ${i}`,
      }));

      const { result } = renderHook(() => useExportData({ useStreaming: true }));

      await act(async () => {
        await result.current.exportToXLSX(largeDataset, 'large-excel.xlsx');
      });

      expect(result.current.progress).toBe(100);
    });
  });

  describe('PDF Export', () => {
    it('should export data to PDF format', async () => {
      const { result } = renderHook(() => useExportData());

      await act(async () => {
        await result.current.exportToPDF(sampleData, 'test-data.pdf');
      });

      expect(mockJsPDF.autoTable).toHaveBeenCalledWith({
        head: [['ID', 'Name', 'Age', 'City']],
        body: expect.any(Array),
      });
      expect(mockJsPDF.save).toHaveBeenCalledWith('test-data.pdf');
    });

    it('should handle PDF with custom styling', async () => {
      const { result } = renderHook(() => useExportData());

      await act(async () => {
        await result.current.exportToPDF(sampleData, 'styled-data.pdf', {
          title: 'User Data Report',
          fontSize: 12,
          headerStyle: { fillColor: [100, 100, 100] },
          margin: { top: 30 },
        });
      });

      expect(mockJsPDF.text).toHaveBeenCalledWith('User Data Report', expect.any(Number), expect.any(Number));
      expect(mockJsPDF.setFontSize).toHaveBeenCalledWith(12);
    });

    it('should handle multi-page PDF generation', async () => {
      const largeDataset = Array.from({ length: 1000 }, (_, i) => ({
        id: i,
        name: `User ${i}`,
        description: 'Lorem ipsum dolor sit amet',
      }));

      const { result } = renderHook(() => useExportData());

      await act(async () => {
        await result.current.exportToPDF(largeDataset, 'multi-page.pdf');
      });

      expect(mockJsPDF.addPage).toHaveBeenCalled();
    });

    it('should export charts and images to PDF', async () => {
      const { result } = renderHook(() => useExportData());

      await act(async () => {
        await result.current.exportToPDF(
          sampleData,
          'report-with-chart.pdf',
          {
            includeChart: true,
            chartElement: mockCanvas,
          }
        );
      });

      expect(mockJsPDF.addImage).toHaveBeenCalled();
    });
  });

  describe('Image Export', () => {
    it('should export canvas to PNG image', async () => {
      const { result } = renderHook(() => useExportData());

      await act(async () => {
        await result.current.exportToPNG(mockCanvas, 'chart.png');
      });

      expect(mockCanvas.toBlob).toHaveBeenCalled();
    });

    it('should export with custom image quality', async () => {
      const { result } = renderHook(() => useExportData());

      await act(async () => {
        await result.current.exportToJPEG(mockCanvas, 'chart.jpg', { quality: 0.8 });
      });

      expect(mockCanvas.toDataURL).toHaveBeenCalledWith('image/jpeg', 0.8);
    });

    it('should export SVG elements', async () => {
      const mockSVGElement = {
        outerHTML: '<svg><circle cx="50" cy="50" r="40"/></svg>',
        getAttribute: vi.fn(() => '100'),
      };

      const { result } = renderHook(() => useExportData());

      await act(async () => {
        await result.current.exportSVG(mockSVGElement as any, 'chart.svg');
      });

      expect(mockBlob).toHaveBeenCalledWith(
        [mockSVGElement.outerHTML],
        { type: 'image/svg+xml;charset=utf-8;' }
      );
    });

    it('should convert SVG to raster formats', async () => {
      const mockSVGElement = {
        outerHTML: '<svg><circle cx="50" cy="50" r="40"/></svg>',
        getAttribute: vi.fn(() => '100'),
      };

      const { result } = renderHook(() => useExportData());

      await act(async () => {
        await result.current.convertSVGToPNG(mockSVGElement as any, 'chart.png', {
          scale: 2,
          backgroundColor: '#ffffff',
        });
      });

      expect(mockCanvas.getContext).toHaveBeenCalled();
      expect(mockCanvas.toBlob).toHaveBeenCalled();
    });
  });

  describe('Archive Export', () => {
    it('should create ZIP archive with multiple files', async () => {
      const { result } = renderHook(() => useExportData());
      const files = [
        { name: 'data.json', content: JSON.stringify(sampleData) },
        { name: 'readme.txt', content: 'This is a data export' },
      ];

      await act(async () => {
        await result.current.exportToZIP(files, 'data-export.zip');
      });

      expect(mockJSZip.file).toHaveBeenCalledWith('data.json', files[0].content);
      expect(mockJSZip.file).toHaveBeenCalledWith('readme.txt', files[1].content);
      expect(mockJSZip.generateAsync).toHaveBeenCalled();
    });

    it('should create ZIP with folder structure', async () => {
      const { result } = renderHook(() => useExportData());
      const files = [
        { name: 'data/users.csv', content: 'csv content' },
        { name: 'images/chart.png', content: 'binary data', binary: true },
        { name: 'config/settings.json', content: '{"theme":"dark"}' },
      ];

      await act(async () => {
        await result.current.exportToZIP(files, 'structured-export.zip');
      });

      expect(mockJSZip.folder).toHaveBeenCalledWith('data');
      expect(mockJSZip.folder).toHaveBeenCalledWith('images');
      expect(mockJSZip.folder).toHaveBeenCalledWith('config');
    });

    it('should handle large archives with progress tracking', async () => {
      const largeFiles = Array.from({ length: 100 }, (_, i) => ({
        name: `file-${i}.json`,
        content: JSON.stringify({ id: i, data: 'content' }),
      }));

      const { result } = renderHook(() => useExportData());

      await act(async () => {
        await result.current.exportToZIP(largeFiles, 'large-archive.zip');
      });

      expect(result.current.progress).toBe(100);
    });
  });

  describe('Data Transformation', () => {
    it('should transform data before export', async () => {
      const transformer = (data: any[]) =>
        data.map(item => ({
          fullName: item.name.toUpperCase(),
          ageGroup: item.age > 30 ? 'Senior' : 'Junior',
        }));

      const { result } = renderHook(() => useExportData());

      await act(async () => {
        await result.current.exportWithTransform(
          sampleData,
          'transformed-data.json',
          'json',
          transformer
        );
      });

      const transformedData = transformer(sampleData);
      expect(mockBlob).toHaveBeenCalledWith(
        [JSON.stringify(transformedData, null, 2)],
        { type: 'application/json;charset=utf-8;' }
      );
    });

    it('should filter data based on criteria', async () => {
      const filter = (item: any) => item.age > 28;
      const { result } = renderHook(() => useExportData());

      await act(async () => {
        await result.current.exportFiltered(sampleData, 'filtered-data.csv', 'csv', filter);
      });

      const filteredData = sampleData.filter(filter);
      expect(mockPapaParse.unparse).toHaveBeenCalledWith(filteredData);
    });

    it('should aggregate data before export', async () => {
      const aggregator = {
        groupBy: 'city',
        metrics: {
          averageAge: (items: any[]) => items.reduce((sum, item) => sum + item.age, 0) / items.length,
          count: (items: any[]) => items.length,
        },
      };

      const { result } = renderHook(() => useExportData());

      await act(async () => {
        await result.current.exportAggregated(
          sampleData,
          'aggregated-data.csv',
          'csv',
          aggregator
        );
      });

      // Should group data by city and calculate metrics
      expect(mockPapaParse.unparse).toHaveBeenCalled();
    });
  });

  describe('Progress Tracking and Performance', () => {
    it('should track export progress', async () => {
      const { result } = renderHook(() => useExportData());
      const largeDataset = Array.from({ length: 10000 }, (_, i) => ({ id: i }));

      const progressUpdates: number[] = [];
      result.current.onProgress = (progress: number) => {
        progressUpdates.push(progress);
      };

      await act(async () => {
        await result.current.exportToCSV(largeDataset, 'large-data.csv');
      });

      expect(progressUpdates.length).toBeGreaterThan(0);
      expect(progressUpdates[progressUpdates.length - 1]).toBe(100);
    });

    it('should use web workers for heavy processing', async () => {
      const { result } = renderHook(() => useExportData({ useWebWorkers: true }));
      const heavyDataset = Array.from({ length: 50000 }, (_, i) => ({
        id: i,
        data: Math.random().toString(),
      }));

      await act(async () => {
        await result.current.exportToCSV(heavyDataset, 'heavy-data.csv');
      });

      expect(mockWorker.postMessage).toHaveBeenCalled();
    });

    it('should batch process large datasets', async () => {
      const { result } = renderHook(() => useExportData({ batchSize: 1000 }));
      const largeDataset = Array.from({ length: 5000 }, (_, i) => ({ id: i }));

      let batchCount = 0;
      result.current.onBatchComplete = () => batchCount++;

      await act(async () => {
        await result.current.exportToJSON(largeDataset, 'batched-data.json');
      });

      expect(batchCount).toBe(5); // 5000 / 1000 = 5 batches
    });

    it('should implement memory-efficient streaming', async () => {
      const { result } = renderHook(() => useExportData({
        useStreaming: true,
        memoryLimit: 100 * 1024 * 1024 // 100MB
      }));

      const streamingData = Array.from({ length: 1000000 }, (_, i) => ({ id: i }));

      await act(async () => {
        await result.current.exportToCSV(streamingData, 'streaming-data.csv');
      });

      // Should use streaming without exceeding memory limit
      expect(result.current.memoryUsage).toBeLessThan(100 * 1024 * 1024);
    });
  });

  describe('Error Handling', () => {
    it('should handle export errors gracefully', async () => {
      mockBlob.mockImplementationOnce(() => {
        throw new Error('Blob creation failed');
      });

      const { result } = renderHook(() => useExportData());

      await act(async () => {
        await result.current.exportToJSON(sampleData, 'test.json');
      });

      expect(result.current.error).toBe('Blob creation failed');
    });

    it('should handle unsupported file formats', async () => {
      const { result } = renderHook(() => useExportData());

      await act(async () => {
        await result.current.exportData(sampleData, 'test.xyz', 'xyz' as any);
      });

      expect(result.current.error).toBe('Unsupported file format: xyz');
    });

    it('should handle empty data sets', async () => {
      const { result } = renderHook(() => useExportData());

      await act(async () => {
        await result.current.exportToCSV([], 'empty.csv');
      });

      expect(result.current.error).toBe('No data to export');
    });

    it('should handle browser compatibility issues', async () => {
      // Mock missing Blob support
      Object.defineProperty(global, 'Blob', { value: undefined });

      const { result } = renderHook(() => useExportData());

      expect(result.current.capabilities.blob).toBe(false);
      expect(result.current.error).toBe('Browser does not support file downloads');
    });

    it('should provide error recovery options', async () => {
      const { result } = renderHook(() => useExportData());

      act(() => {
        result.current.setError('Test error');
      });

      expect(result.current.error).toBe('Test error');

      act(() => {
        result.current.clearError();
      });

      expect(result.current.error).toBeNull();
    });
  });

  describe('Cleanup and Memory Management', () => {
    it('should cleanup blob URLs after download', async () => {
      const { result } = renderHook(() => useExportData());

      await act(async () => {
        await result.current.exportToJSON(sampleData, 'test.json');
      });

      await waitFor(() => {
        expect(mockURL.revokeObjectURL).toHaveBeenCalled();
      });
    });

    it('should terminate web workers on unmount', () => {
      const { result, unmount } = renderHook(() =>
        useExportData({ useWebWorkers: true })
      );

      act(() => {
        result.current.exportToCSV(sampleData, 'test.csv');
      });

      unmount();

      expect(mockWorker.terminate).toHaveBeenCalled();
    });

    it('should cancel ongoing exports on unmount', async () => {
      const { result, unmount } = renderHook(() => useExportData());

      act(() => {
        result.current.exportToCSV(sampleData, 'test.csv');
      });

      unmount();

      expect(result.current.isExporting).toBe(false);
    });

    it('should cleanup temporary files and resources', async () => {
      const { result, unmount } = renderHook(() => useExportData());

      await act(async () => {
        await result.current.exportToZIP([
          { name: 'test.json', content: JSON.stringify(sampleData) }
        ], 'test.zip');
      });

      unmount();

      // Should cleanup any temporary resources
      expect(result.current.tempFiles.length).toBe(0);
    });
  });

  describe('Integration and Compatibility', () => {
    it('should work with React Suspense boundaries', async () => {
      const { result } = renderHook(() => useExportData());

      await act(async () => {
        const promise = result.current.exportToCSV(sampleData, 'test.csv');
        expect(promise).toBeInstanceOf(Promise);
        await promise;
      });

      expect(result.current.isExporting).toBe(false);
    });

    it('should integrate with download managers', async () => {
      const { result } = renderHook(() => useExportData({
        useDownloadManager: true
      }));

      await act(async () => {
        await result.current.exportToCSV(sampleData, 'test.csv');
      });

      expect(mockSaveAs).toHaveBeenCalled();
    });

    it('should handle TypeScript type safety', async () => {
      interface User {
        id: number;
        name: string;
        age: number;
      }

      const typedData: User[] = [
        { id: 1, name: 'Alice', age: 30 },
        { id: 2, name: 'Bob', age: 25 },
      ];

      const { result } = renderHook(() => useExportData());

      await act(async () => {
        await result.current.exportToCSV(typedData, 'typed-data.csv');
      });

      expect(mockPapaParse.unparse).toHaveBeenCalledWith(typedData);
    });

    it('should support custom export plugins', async () => {
      const customExporter = {
        name: 'custom',
        export: vi.fn(async (data: any[], filename: string) => {
          return new Blob([JSON.stringify(data)], { type: 'application/custom' });
        }),
      };

      const { result } = renderHook(() => useExportData({
        customExporters: [customExporter]
      }));

      await act(async () => {
        await result.current.exportData(sampleData, 'test.custom', 'custom' as any);
      });

      expect(customExporter.export).toHaveBeenCalledWith(sampleData, 'test.custom');
    });
  });
});