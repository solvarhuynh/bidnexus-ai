import { createContext, useContext, useEffect, useRef, useState } from 'react'
import {
  AccessibilityInfo, ActivityIndicator, Animated, Image, ImageBackground,
  Pressable, ScrollView, StyleSheet, Switch, Text, View,
} from 'react-native'
import { StatusBar } from 'expo-status-bar'
import * as DocumentPicker from 'expo-document-picker'
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context'
import { useFonts } from 'expo-font'
import * as Haptics from 'expo-haptics'
import Svg, { Path } from 'react-native-svg'
import { analyze, calculate, loadCatalog } from './api'
import type { Analysis, Catalog, Result, Scenario } from './api'

const ReducedMotion = createContext(true)
const fonts = {
  BeVietnam: require('@expo-google-fonts/be-vietnam-pro/400Regular/BeVietnamPro_400Regular.ttf'),
  BeVietnamMedium: require('@expo-google-fonts/be-vietnam-pro/500Medium/BeVietnamPro_500Medium.ttf'),
  BeVietnamSemibold: require('@expo-google-fonts/be-vietnam-pro/600SemiBold/BeVietnamPro_600SemiBold.ttf'),
  Manrope: require('@expo-google-fonts/manrope/500Medium/Manrope_500Medium.ttf'),
  ManropeSemibold: require('@expo-google-fonts/manrope/600SemiBold/Manrope_600SemiBold.ttf'),
}

const tabs = [
  ['Tổng quan', 'M3 10 12 3l9 7v11h-6v-7H9v7H3z'],
  ['Kịch bản', 'M3 6h18M3 12h18M3 18h18M8 3v6M16 9v6M10 15v6'],
  ['Liên danh', 'M3 3h7v7H3zM14 14h7v7h-7zM10 6h8v8M6 10v8h8'],
  ['Hồ sơ', 'M5 3h9l5 5v13H5zM14 3v6h5M9 13h6M9 17h5'],
] as const

function millions(value: number | null) {
  return value === null ? '—' : (value / 1e6).toLocaleString('vi-VN') + ' triệu ₫'
}

function Action({ label, onPress, secondary = false, disabled = false }: {
  label: string; onPress: () => void; secondary?: boolean; disabled?: boolean
}) {
  const reduced = useContext(ReducedMotion)
  const scale = useRef(new Animated.Value(1)).current
  function press(pressed: boolean) {
    if (reduced) return
    Animated.spring(scale, { toValue: pressed ? .97 : 1, damping: 18, stiffness: 350, mass: .6, useNativeDriver: true }).start()
  }
  return <Animated.View style={{ transform: [{ scale }] }}>
    <Pressable accessibilityRole="button" disabled={disabled} onPress={() => {
      void Haptics.selectionAsync().catch(() => {})
      onPress()
    }} onPressIn={() => press(true)} onPressOut={() => press(false)}
    style={[s.action, secondary && s.secondary, disabled && s.dim]}>
    <Text style={[s.buttonText, secondary && s.ink]}>{label}</Text>
  </Pressable></Animated.View>
}

function Metric({ label, value }: { label: string; value: string }) {
  return <View style={s.row}><Text style={s.label}>{label}</Text><Text style={s.value}>{value}</Text></View>
}

function Summary({ result }: { result: Result }) {
  const { scenario, input } = result
  return <ImageBackground source={require('./tide.jpg')} imageStyle={s.art} style={s.hero}>
    <Text style={s.soft}>Lợi nhuận dự kiến</Text>
    <Text adjustsFontSizeToFit numberOfLines={1} style={s.amount}>
      {scenario.status === 'INFEASIBLE' ? 'Không khả thi' : millions(scenario.profit_vnd)}
    </Text>
    <View style={s.row}>
      <View><Text style={s.soft}>Danh mục</Text><Text style={s.white}>{scenario.selected.join(' + ') || '—'}</Text></View>
      <View><Text style={s.soft}>Nhân sự</Text>
        <Text style={s.white}>{scenario.peak_staff ?? '—'} / {input.staff_capacity}</Text></View>
    </View>
  </ImageBackground>
}

function Stepper({ label, value, max, step, change }: {
  label: string; value: number; max: number; step: number; change: (value: number) => void
}) {
  return <View style={s.row}>
    <Text style={s.label}>{label}</Text>
    <View style={s.stepper}>
      <Action label="−" secondary disabled={value <= 0} onPress={() => change(value - step)} />
      <Text style={s.value}>{value}</Text>
      <Action label="+" secondary disabled={value >= max} onPress={() => change(value + step)} />
    </View>
  </View>
}

function toggle(ids: string[], id: string) {
  return ids.includes(id) ? ids.filter(item => item !== id) : [...ids, id]
}

function Workspace() {
  const [tab, setTab] = useState(0)
  const [catalog, setCatalog] = useState<Catalog>()
  const [draft, setDraft] = useState<Scenario>()
  const [result, setResult] = useState<Result>()
  const [analysis, setAnalysis] = useState<Analysis>()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const scroll = useRef<React.ComponentRef<typeof ScrollView>>(null)
  const fade = useRef(new Animated.Value(1)).current
  const indicator = useRef(new Animated.Value(0)).current
  const [railWidth, setRailWidth] = useState(0)
  const reduced = useContext(ReducedMotion)

  async function run(task: () => Promise<void>) {
    setBusy(true)
    setError('')
    try {
      await task()
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Vui lòng thử lại.')
    } finally {
      setBusy(false)
    }
  }

  function start() {
    void run(async () => {
      const data = await loadCatalog()
      const initial = await calculate(data.defaults)
      setCatalog(data)
      setDraft(data.defaults)
      setResult(initial)
    })
  }

  useEffect(start, [])
  useEffect(() => {
    scroll.current?.scrollTo({ y: 0, animated: false })
    if (reduced) { fade.setValue(1); return }
    fade.setValue(0)
    Animated.timing(fade, { toValue: 1, duration: 240, useNativeDriver: true }).start()
    return () => fade.stopAnimation()
  }, [tab, fade, reduced])
  useEffect(() => {
    const target = tab * railWidth / tabs.length
    if (reduced) { indicator.setValue(target); return }
    Animated.spring(indicator, { toValue: target, damping: 25, stiffness: 300, mass: .8, useNativeDriver: true }).start()
    return () => indicator.stopAnimation()
  }, [tab, railWidth, indicator, reduced])

  function submit(next: Scenario) {
    void run(async () => {
      const response = await calculate(next)
      setResult(response)
      setDraft(response.input)
    })
  }

  function readPdf(sample: boolean) {
    void run(async () => {
      const selection = sample ? undefined : await DocumentPicker.getDocumentAsync({
        type: 'application/pdf', copyToCacheDirectory: true,
      })
      if (selection?.canceled) return
      setAnalysis(undefined)
      setAnalysis(await analyze(selection?.assets[0]))
    })
  }

  const ready = catalog && draft && result
  return <SafeAreaView style={s.app}>
    <StatusBar style="dark" />
    <View style={s.header}>
      <Image source={require('./icon.png')} style={s.logo} />
      <Text style={s.name}>BidNexus AI</Text>
      <Text style={s.label}>Dữ liệu giả lập</Text>
    </View>
    <ScrollView ref={scroll} contentContainerStyle={s.scroll} showsVerticalScrollIndicator={false}>
      <Animated.View style={[s.stack, { opacity: fade, transform: [{
        translateY: fade.interpolate({ inputRange: [0, 1], outputRange: [6, 0] }),
      }] }]}>
        <Text accessibilityRole="header" style={s.title}>{tabs[tab][0]}</Text>
        {busy && <ActivityIndicator color="#13745e" />}
        {!!error && <Text accessibilityRole="alert" style={s.error}>{error}</Text>}
        {!ready && !busy && <Action label="Thử lại" onPress={start} />}
        {catalog && draft && result && <>
          {tab <= 1 && <Summary result={result} />}
          {tab === 0 && <>
            <View style={s.card}>
              <Text style={s.heading}>Nguồn lực</Text>
              <Metric label="Thiết bị" value={(result.scenario.peak_equipment ?? '—') + ' / ' + result.input.equipment_capacity} />
              <Metric label="Biên lợi nhuận" value={result.scenario.margin_bps === null ? '—' :
                (result.scenario.margin_bps / 100).toLocaleString('vi-VN') + '%'} />
            </View>
            <View style={s.card}>
              <Text style={s.heading}>Lãi cơ sở</Text>
              {catalog.bids.map(bid => <View key={bid.id} style={s.row}>
                <Text style={s.value}>Gói {bid.id}</Text>
                <Text style={s.chosen}>{result.scenario.selected.includes(bid.id) ? 'Đã chọn' : ''}</Text>
                <Text style={s.value}>{millions(bid.revenue_vnd - bid.cost_vnd)}</Text>
              </View>)}
            </View>
            <Action label="Thử kịch bản" onPress={() => setTab(1)} />
          </>}
          {tab === 1 && <>
            <View style={s.card} pointerEvents={busy ? 'none' : 'auto'}>
              <Metric label="Lợi nhuận cơ sở" value={millions(result.baseline.profit_vnd)} />
              <Stepper label="Nhân sự" value={draft.staff_capacity} max={30} step={1}
                change={staff_capacity => setDraft({ ...draft, staff_capacity })} />
              <Stepper label="Tăng chi B (triệu ₫)" step={10} max={1000}
                value={(draft.cost_deltas_vnd.B ?? 0) / 1e6}
                change={value => setDraft({ ...draft, cost_deltas_vnd: { ...draft.cost_deltas_vnd, B: value * 1e6 } })} />
              {catalog.bids.map(bid => <View key={bid.id} style={s.row}>
                <Text style={s.label}>Ép chọn gói {bid.id}</Text>
                <Switch accessibilityLabel={'Ép chọn gói ' + bid.id} value={draft.forced_ids.includes(bid.id)}
                  onValueChange={() => setDraft({ ...draft, forced_ids: toggle(draft.forced_ids, bid.id) })} />
              </View>)}
            </View>
            {JSON.stringify(draft) !== JSON.stringify(result.input) && <Text style={s.label}>Thông số mới chưa được tính.</Text>}
            <Action disabled={busy} label="Tính lại" onPress={() => submit(draft)} />
            <Action disabled={busy} label="Đặt lại" secondary onPress={() => submit(catalog.defaults)} />
          </>}
          {tab === 2 && <>
            <View style={s.card}>
              <Text style={s.heading}>Phương án khả thi</Text>
              {result.consortium.options.map(option => <Metric key={option.member_ids.join()}
                label={option.member_ids.join(' + ')} value="Đạt" />)}
              {!result.consortium.options.length && <Text style={s.label}>Chưa có tổ hợp phù hợp.</Text>}
            </View>
            <View style={s.card}>
              <Text style={s.heading}>Đối tác rút lui</Text>
              {catalog.companies.filter(company => company.id !== 'X').map(company =>
                <View style={s.row} key={company.id}>
                  <Text style={s.label}>{company.id} · {company.staff} người</Text>
                  <Switch accessibilityLabel={company.id + ' rút lui'} disabled={busy}
                    value={result.input.withdrawn_ids.includes(company.id)}
                    onValueChange={() => {
                      const withdrawn_ids = toggle(result.input.withdrawn_ids, company.id)
                      void run(async () => {
                        setResult(await calculate({ ...result.input, withdrawn_ids }))
                        setDraft({ ...draft, withdrawn_ids })
                      })
                    }} />
                </View>)}
            </View>
          </>}
          {tab === 3 && <>
            <Text style={s.label}>PDF thử nghiệm tối đa 5 MiB. Tệp được gửi đến máy chủ BidNexus.</Text>
            <Action label="Chọn PDF" disabled={busy} onPress={() => readPdf(false)} />
            <Action label="Đọc hồ sơ mẫu" disabled={busy} secondary onPress={() => readPdf(true)} />
            {analysis && <>
              <Text style={s.heading}>{analysis.pages.length} trang · Chưa xác minh</Text>
              {analysis.needs_ocr && <Text style={s.error}>Có trang cần OCR.</Text>}
              {analysis.pages.map(page => <View key={page.page_number} style={s.card}>
                <Text style={s.value}>Trang {page.page_number}</Text>
                <Text selectable style={s.label}>{page.text || 'Chưa đọc được văn bản'}</Text>
              </View>)}
            </>}
          </>}
        </>}
      </Animated.View>
    </ScrollView>
    <View style={s.tabs} onLayout={event => setRailWidth(event.nativeEvent.layout.width)}>
      <Animated.View pointerEvents="none" style={[s.tabIndicator, { width: railWidth / tabs.length,
        transform: [{ translateX: indicator }] }]} />
      {tabs.map(([name, path], index) => <Pressable key={name} accessibilityRole="tab"
        accessibilityState={{ selected: tab === index }} disabled={busy}
        style={s.tab} onPress={() => {
          if (tab !== index) void Haptics.selectionAsync().catch(() => {})
          setError(''); setTab(index)
        }}>
        <Svg width={22} height={22} viewBox="0 0 24 24">
          <Path d={path} stroke={tab === index ? '#08674f' : '#707978'} strokeWidth={1.8}
            strokeLinecap="round" strokeLinejoin="round" fill="none" />
        </Svg>
        <Text style={[s.caption, tab === index && s.chosen]}>{name}</Text>
      </Pressable>)}
    </View>
  </SafeAreaView>
}

export default function App() {
  const [loaded, fontError] = useFonts(fonts)
  const [reduced, setReduced] = useState(true)
  useEffect(() => {
    let active = true
    void AccessibilityInfo.isReduceMotionEnabled().then(value => { if (active) setReduced(value) })
    const subscription = AccessibilityInfo.addEventListener('reduceMotionChanged', setReduced)
    return () => { active = false; subscription.remove() }
  }, [])
  return <SafeAreaProvider><ReducedMotion.Provider value={reduced}>
    {loaded || fontError ? <Workspace /> : <View style={s.loading}><ActivityIndicator color="#247d6b" /></View>}
  </ReducedMotion.Provider></SafeAreaProvider>
}

const s = StyleSheet.create({
  loading: { flex: 1, backgroundColor: '#eef2ef', alignItems: 'center', justifyContent: 'center' },
  app: { flex: 1, backgroundColor: '#eef2ef' },
  header: { flexDirection: 'row', alignItems: 'center', gap: 9, padding: 18 },
  name: { fontFamily: 'ManropeSemibold', fontSize: 17, letterSpacing: -0.5, flex: 1, color: '#1d2c28' },
  logo: { width: 32, height: 32, borderRadius: 10 },
  scroll: { paddingHorizontal: 16, paddingBottom: 32 },
  stack: { gap: 16, maxWidth: 640, width: '100%', alignSelf: 'center' },
  title: { fontFamily: 'ManropeSemibold', fontSize: 34, lineHeight: 48, letterSpacing: -1.3, color: '#1d2c28', marginBottom: 4 },
  art: { width: '100%', height: '100%', borderRadius: 24 },
  hero: { padding: 24, backgroundColor: '#0b302f', borderRadius: 24, overflow: 'hidden', gap: 8, borderWidth: 1, borderColor: '#ffffff45', boxShadow: '0 6px 14px -5px #143c3450' },
  amount: { fontFamily: 'Manrope', fontSize: 42, lineHeight: 58, letterSpacing: -1.5, color: 'white', marginBottom: 24, fontVariant: ['tabular-nums'] },
  white: { fontFamily: 'ManropeSemibold', fontSize: 20, color: 'white', marginTop: 4 },
  soft: { fontFamily: 'BeVietnam', color: '#eefbf7', fontSize: 13 },
  row: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 8, minHeight: 42 },
  stepper: { flexDirection: 'row', alignItems: 'center', gap: 12 },
  action: { minHeight: 48, minWidth: 44, paddingHorizontal: 12, justifyContent: 'center', alignItems: 'center', backgroundColor: '#183f34', borderRadius: 14, borderWidth: 1, borderColor: '#ffffff20', boxShadow: '0 3px 6px -2px #153d2338' },
  secondary: { backgroundColor: '#f8faf8', borderColor: '#dce5df', boxShadow: '0 1px 2px #143c340a' },
  dim: { opacity: 0.45 },
  buttonText: { fontFamily: 'BeVietnamMedium', color: 'white', fontSize: 14 },
  ink: { color: '#17201f' },
  card: { borderRadius: 20, padding: 20, backgroundColor: 'white', gap: 8, borderWidth: 1, borderColor: '#ffffff', boxShadow: '0 2px 3px #102b2005, 0 8px 20px -8px #102b2018' },
  heading: { fontFamily: 'ManropeSemibold', fontSize: 19, lineHeight: 28, letterSpacing: -0.45, marginBottom: 4, color: '#1d2c28' },
  value: { fontFamily: 'BeVietnamMedium', color: '#1d2c28', fontSize: 14, fontVariant: ['tabular-nums'] },
  label: { fontFamily: 'BeVietnam', fontSize: 13, color: '#64716b', lineHeight: 22, flexShrink: 1 },
  tabs: { position: 'relative', flexDirection: 'row', backgroundColor: 'white', paddingVertical: 8, borderTopWidth: 1, borderTopColor: '#e6ece8', boxShadow: '0 -4px 20px #102b2008' },
  tabIndicator: { position: 'absolute', top: 6, bottom: 6, left: 0, backgroundColor: '#eaf2ec', borderRadius: 16 },
  tab: { flex: 1, alignItems: 'center', justifyContent: 'center', minHeight: 52, gap: 5 },
  caption: { fontFamily: 'BeVietnam', fontSize: 11, color: '#646f6c' },
  chosen: { fontFamily: 'BeVietnamMedium', fontSize: 12, color: '#08674f' },
  error: { fontFamily: 'BeVietnam', color: '#932c25', fontSize: 14, lineHeight: 22 },
})
