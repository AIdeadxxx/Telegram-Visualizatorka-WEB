import React, { useEffect, useRef } from "react";
import * as echarts from "echarts";
import { useAppStore } from "@/store/useAppStore";

interface EChartBoxProps {
  option: echarts.EChartsCoreOption;
  height?: number | string;
  className?: string;
}

export const EChartBox: React.FC<EChartBoxProps> = ({
  option,
  height = 280,
  className = "",
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const chartRef = useRef<echarts.ECharts | null>(null);
  const { theme } = useAppStore();

  useEffect(() => {
    if (!containerRef.current) return;
    const instance = echarts.init(containerRef.current);
    chartRef.current = instance;

    const ro = new ResizeObserver(() => {
      instance.resize();
    });
    ro.observe(containerRef.current);

    return () => {
      ro.disconnect();
      instance.dispose();
      chartRef.current = null;
    };
  }, []);

  useEffect(() => {
    if (!chartRef.current) return;
    const isDark = theme === "dark";
    chartRef.current.setOption(
      {
        backgroundColor: "transparent",
        textStyle: {
          fontFamily: "Inter, system-ui, sans-serif",
          color: isDark ? "#9E98B3" : "#5E5673",
        },
        ...option,
      },
      true
    );
  }, [option, theme]);

  return (
    <div
      ref={containerRef}
      style={{ height: typeof height === "number" ? `${height}px` : height }}
      className={`w-full ${className}`}
    />
  );
};
