import "@testing-library/jest-dom";

// jsdom ResizeObserver mock for ECharts
class MockResizeObserver {
  observe() {}
  unobserve() {}
  disconnect() {}
}

globalThis.ResizeObserver = MockResizeObserver as unknown as typeof ResizeObserver;
