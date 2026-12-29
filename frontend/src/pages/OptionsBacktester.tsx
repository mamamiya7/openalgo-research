import { useNavigate } from 'react-router'
import { OptionsBacktestPanel } from '@/components/trading/OptionsBacktestPanel'

export default function OptionsBacktester() {
  const navigate = useNavigate()
  return <OptionsBacktestPanel backLabel="Back to Tools" onOpenChart={() => void navigate('/tools')} />
}
