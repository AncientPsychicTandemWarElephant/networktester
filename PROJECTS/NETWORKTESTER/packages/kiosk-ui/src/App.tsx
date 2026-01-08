import { Routes, Route } from 'react-router-dom';
import MainMenu from './pages/MainMenu';
import ProductionTest from './pages/ProductionTest';
import NetworkScan from './pages/NetworkScan';
import LoadTest from './pages/LoadTest';
import InterferenceTest from './pages/InterferenceTest';
import Settings from './pages/Settings';

function App() {
  return (
    <div className="min-h-screen bg-background text-white">
      <Routes>
        <Route path="/" element={<MainMenu />} />
        <Route path="/production-test" element={<ProductionTest />} />
        <Route path="/network-scan" element={<NetworkScan />} />
        <Route path="/load-test" element={<LoadTest />} />
        <Route path="/interference-test" element={<InterferenceTest />} />
        <Route path="/settings" element={<Settings />} />
      </Routes>
    </div>
  );
}

export default App;
