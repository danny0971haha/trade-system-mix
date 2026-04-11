document.addEventListener("DOMContentLoaded", function () {
  const chartDataElement = document.getElementById("chart-data");
  if (!chartDataElement) return;

  const chartData = JSON.parse(chartDataElement.textContent);
  const chartContainer = document.getElementById("tradingview-chart");
  if (!chartContainer) return;

  const chart = LightweightCharts.createChart(chartContainer, {
    width: chartContainer.clientWidth,
    height: 500,
    layout: { background: { color: "#ffffff" }, textColor: "#333" },
    grid: {
      vertLines: { color: "#f0f0f0" },
      horzLines: { color: "#f0f0f0" },
    },
    crosshair: { mode: LightweightCharts.CrosshairMode.Normal },
    timeScale: { timeVisible: false, secondsVisible: false },
  });

  const candlestickSeries = chart.addCandlestickSeries({
    upColor: "#26a69a",
    downColor: "#ef5350",
    borderVisible: false,
    wickUpColor: "#26a69a",
    wickDownColor: "#ef5350",
  });

  candlestickSeries.setData(chartData.bars);

  if (chartData.bars.length > 0) {
    const volumeSeries = chart.addHistogramSeries({
      color: "#787b86",
      priceFormat: { type: "volume" },
      priceScaleId: "volume",
    });

    chart.priceScale("volume").applyOptions({
      scaleMargins: { top: 0.8, bottom: 0 },
    });

    volumeSeries.setData(
      chartData.bars.map(function (bar) {
        return {
          time: bar.time,
          value: bar.volume,
          color: bar.close >= bar.open ? "#26a69a66" : "#ef535066",
        };
      })
    );
  }

  var sma20Data = chartData.indicators.sma20 || [];
  var sma60Data = chartData.indicators.sma60 || [];

  if (sma20Data.length > 0) {
    chart
      .addLineSeries({ color: "#2196F3", lineWidth: 1 })
      .setData(sma20Data);
  }

  if (sma60Data.length > 0) {
    chart
      .addLineSeries({ color: "#FF9800", lineWidth: 1 })
      .setData(sma60Data);
  }

  var ema12Data = chartData.indicators.ema12 || [];
  var ema26Data = chartData.indicators.ema26 || [];

  if (ema12Data.length > 0) {
    chart
      .addLineSeries({ color: "#4CAF50", lineWidth: 1 })
      .setData(ema12Data);
  }

  if (ema26Data.length > 0) {
    chart
      .addLineSeries({ color: "#9C27B0", lineWidth: 1 })
      .setData(ema26Data);
  }

  var rsiChartContainer = document.getElementById("rsi-chart");
  var rsiData = chartData.indicators.rsi14 || [];

  if (rsiChartContainer && rsiData.length > 0) {
    var rsiChart = LightweightCharts.createChart(rsiChartContainer, {
      width: rsiChartContainer.clientWidth,
      height: 150,
      layout: { background: { color: "#ffffff" }, textColor: "#333" },
      grid: {
        vertLines: { color: "#f0f0f0" },
        horzLines: { color: "#f0f0f0" },
      },
      timeScale: { timeVisible: false, secondsVisible: false },
    });

    var rsiLine = rsiChart.addLineSeries({ color: "#673AB7", lineWidth: 1 });
    rsiLine.setData(rsiData);

    rsiLine.createPriceLine({ price: 70, color: "#ef5350", lineStyle: 2 });
    rsiLine.createPriceLine({ price: 30, color: "#26a69a", lineStyle: 2 });
  }

  var macdChartContainer = document.getElementById("macd-chart");
  var macdLineData = chartData.indicators.macd_line || [];
  var macdSignalData = chartData.indicators.macd_signal || [];
  var macdHistogramData = chartData.indicators.macd_histogram || [];

  if (macdChartContainer && macdLineData.length > 0) {
    var macdChart = LightweightCharts.createChart(macdChartContainer, {
      width: macdChartContainer.clientWidth,
      height: 150,
      layout: { background: { color: "#ffffff" }, textColor: "#333" },
      grid: {
        vertLines: { color: "#f0f0f0" },
        horzLines: { color: "#f0f0f0" },
      },
      timeScale: { timeVisible: false, secondsVisible: false },
    });

    macdChart
      .addLineSeries({ color: "#2196F3", lineWidth: 1 })
      .setData(macdLineData);

    macdChart
      .addLineSeries({ color: "#FF9800", lineWidth: 1 })
      .setData(macdSignalData);

    macdChart.addHistogramSeries().setData(
      macdHistogramData.map(function (item) {
        return {
          time: item.time,
          value: item.value,
          color: item.value >= 0 ? "#26a69a66" : "#ef535066",
        };
      })
    );
  }

  window.addEventListener("resize", function () {
    chart.applyOptions({ width: chartContainer.clientWidth });
  });
});
