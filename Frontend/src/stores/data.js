import { ref, watch } from 'vue'
import { defineStore } from 'pinia'
import axios from 'axios'
import { useI18n } from 'vue-i18n'
import Fuse from 'fuse.js'
import leven from 'leven'

import { parseQueryToRpn, evaluateRpnBoolean } from '../searchUtils/index'

export const useDataStore = defineStore('dataStore', () => {
  const { locale } = useI18n() // Only expose locale, not t

  const originalData = ref([])
  const data = ref([])
  const filteredData = ref([])
  const searchedData = ref([])
  const currentPage = ref(1)
  const numberOfPages = ref(1)
  const isLoggedIn = ref(false)
  const loginChecked = ref(false)
  const isInitialized = ref(false)
  const sortColumn = ref('')
  const sortDirection = ref('none')
  const searchTerm = ref('')
  const isLoading = ref(false) // New ref for loading state
  const filterValues = ref({
  yksikko: null,
  huone: null,
  vastuuhenkilo: null,
  tilanne: null,
})
 
  const updateVisibleData = () => {
    // Tehdään kopio hakutuloksista
    let displayData = [...searchedData.value]
    
    // Jos lajittelukriteeri on asetettu, lajitellaan data
    if (sortColumn.value && sortDirection.value !== 'none') {
      displayData.sort((a, b) => {
        const valA = (a[sortColumn.value.toLowerCase()] || '').toString().toLowerCase()
        const valB = (b[sortColumn.value.toLowerCase()] || '').toString().toLowerCase()
        const comp = valA.localeCompare(valB)
        return sortDirection.value === 'asc' ? comp : -comp
      })
    }
    
    // Tehdään sivutus lopuksi
    data.value = displayData.slice((currentPage.value - 1) * 15, currentPage.value * 15)
  }

  const matchesBooleanQuery = (item, query) => {

    const getFieldValue = (obj, field) => {
      const v = obj[field]
      return v === undefined || v === null ? '' : String(v).toLowerCase()
    }

    const anyFieldIncludes = (lower) => (
      (item.id !== undefined && item.id !== null && item.id.toString().includes(lower)) ||
      (item.tay_numero && item.tay_numero.toLowerCase().includes(lower)) ||
      (item.sarjanumero && item.sarjanumero.toLowerCase().includes(lower)) ||
      (item.toimituspvm && item.toimituspvm.toString().toLowerCase().includes(lower)) ||
      (item.toimittaja && item.toimittaja.toLowerCase().includes(lower)) ||
      (item.lisatieto && item.lisatieto.toLowerCase().includes(lower)) ||
      (item.vanha_sijainti && item.vanha_sijainti.toLowerCase().includes(lower)) ||
      (item.tuotenimi && item.tuotenimi.toLowerCase().includes(lower)) ||
      (item.merkki_ja_malli && item.merkki_ja_malli.toLowerCase().includes(lower)) ||
      (item.yksikko && item.yksikko.toLowerCase().includes(lower)) ||
      (item.kampus && item.kampus.toLowerCase().includes(lower)) ||
      (item.rakennus && item.rakennus.toLowerCase().includes(lower)) ||
      (item.huone && item.huone.toLowerCase().includes(lower)) ||
      (item.vastuuhenkilo && item.vastuuhenkilo.toLowerCase().includes(lower)) ||
      (item.tilanne && item.tilanne.toLowerCase().includes(lower))
    )

    const itemMatchesSingleTerm = (symbol) => {
      const lower = String(symbol.value || '').toLowerCase()
      if (symbol.fieldName) {
        // Field targeted search
        const fieldLower = getFieldValue(item, symbol.fieldName)
        return fieldLower.includes(lower)
      }
      // Fallback: any field
      return anyFieldIncludes(lower)
    }

    const rpn = parseQueryToRpn(query)
    return evaluateRpnBoolean(rpn, item, itemMatchesSingleTerm)
  }

  const fetchData = async () => {
    try {
      const res = await axios.get('/api/instruments/', {
        withCredentials: true
      });
      originalData.value = res.data
      data.value = res.data.slice(0, 15)
      numberOfPages.value = Math.ceil(res.data.length / 15)
      searchedData.value = res.data
      filteredData.value = res.data
    } catch (error) {
      // Error fetching data
    }
  }

  const deleteObject = async (id) => {
    originalData.value = originalData.value.filter(o => o.id !== id)
    filteredData.value = filteredData.value.filter(o => o.id !== id)
    searchedData.value = searchedData.value.filter(o => o.id !== id)
    updateVisibleData()
  }

  const updateObject = (object) => {
    originalData.value = originalData.value.map(obj => 
      obj.id === object.id ? {...obj, ...object} : obj
    )
    filteredData.value = filteredData.value.map(obj => 
      obj.id === object.id ? {...obj, ...object} : obj
    )
    searchedData.value = searchedData.value.map(obj => 
      obj.id === object.id ? {...obj, ...object} : obj
    )
    updateVisibleData()
  }
  const addObject = (object) => {
    originalData.value.push(object)
    updateVisibleData()
  }
  const filterData = ({yksikko, huone, vastuuhenkilo, tilanne}) => {
    // TODO Add cookie flags for live build
    if (yksikko !== undefined) {
    filterValues.value.yksikko = yksikko
    document.cookie = `YksikkoFilter=${encodeURIComponent(yksikko || '')}; Path=/` /*; Secure; SameSite=Strict*/
    }
    if (huone !== undefined) {
      filterValues.value.huone = huone
      document.cookie = `HuoneFilter=${encodeURIComponent(huone || '')}; Path=/` /*; Secure; SameSite=Strict*/
    }
    if (vastuuhenkilo !== undefined) {
      filterValues.value.vastuuhenkilo = vastuuhenkilo
      document.cookie = `VastuuHFilter=${encodeURIComponent(vastuuhenkilo || '')}; Path=/` /*; Secure; SameSite=Strict*/
    }
    if (tilanne !== undefined) {
      filterValues.value.tilanne = tilanne
      document.cookie = `TilanneFilter=${encodeURIComponent(tilanne || '')}; Path=/` /*; Secure; SameSite=Strict*/
    }

    applySearchAndFilter()
  
  }

  function searchData(term) {
    // TODO Add cookie flags for live build
    searchTerm.value = term
    document.cookie = `InstrumentSearchTerm=${encodeURIComponent(searchTerm.value)}; path=/`; /*; Secure; SameSite=Strict*/
    applySearchAndFilter()
}

  const applySearchAndFilter = async () => { // Made synchronous as backend handles search
    isLoading.value = true // Set loading to true
    const searchValue = searchTerm.value.trim()
    const lowerSearch = searchValue.toLowerCase()

    // Apply filters
    const filtered = originalData.value.filter(item => {
      let match = true
      if (filterValues.value.yksikko)
        match = match && item.yksikko === filterValues.value.yksikko
      if (filterValues.value.huone)
        match = match && item.huone === filterValues.value.huone
      if (filterValues.value.vastuuhenkilo)
        match = match && item.vastuuhenkilo === filterValues.value.vastuuhenkilo
      if (filterValues.value.tilanne)
        match = match && item.tilanne === filterValues.value.tilanne
      return match
    })
    
    filteredData.value = filtered

    // Apply search term
    let results = filtered
    if (lowerSearch) {
      const hasBooleanOperator = /\b(AND|OR|NOT)\b/i.test(searchTerm.value) || /\b[A-Za-z_][A-Za-z0-9_]*\s*:/i.test(searchTerm.value)
      if (hasBooleanOperator) {
        results = filtered.filter((item) => matchesBooleanQuery(item, searchTerm.value))
      } else {
        const fuseOptions = {
          keys: [
            { name: 'tuotenimi', weight: 5 },
            { name: 'tuotenimi_en', weight: 2 },
            { name: 'merkki_ja_malli', weight: 3 },
            { name: 'tay_numero', weight: 4 },
            { name: 'sarjanumero', weight: 2 },
            { name: 'vastuuhenkilo', weight: 1},
            { name: 'tilanne', weight: 1 },
            { name: 'vanha_sijainti', weight: 0.8 },
            { name: 'toimittaja', weight: 0.8 },
            { name: 'yksikko', weight: 0.8 },
            { name: 'kampus', weight: 0.5 },
            { name: 'rakennus', weight: 0.5 },
            { name: 'huone', weight: 0.5 },
            { name: 'lisatieto', weight: 0.2 },
          ],
            threshold: 0.2, // 0.0 exact match, 1.0 loose match
            findAllMatches: true,
            minMatchCharLength: 3,
            ignoreLocation: true,
            shouldSort: false,
            includeMatches: true,
        };
        
        const fuse = new Fuse(filtered, fuseOptions);
        const fuseResults = fuse.search(searchTerm.value);

        results = fuseResults
          .map(r => {
            // Find the most relevant matched key (highest weight)
            let matchedField = 'tuotenimi';
            if (r.matches && r.matches.length > 0) {
              // Find match with highest weight
              matchedField = r.matches.reduce((best, current) => {
                const currentWeight = fuseOptions.keys.find(k => k.name === current.key)?.weight || 0;
                const bestWeight = fuseOptions.keys.find(k => k.name === best.key)?.weight || 0;
                return currentWeight > bestWeight ? current : best;
              }).key;
            }

            // Compute Levenshtein distance to the search term for the matched field
            const fieldValue = (r.item[matchedField] || '').toLowerCase();
            return {
              ...r,
              distance: leven(lowerSearch, fieldValue),
              matchedField
            };
          })
          .sort((a, b) => a.distance - b.distance) // smaller distance = closer match
          .map(r => r.item);

        // Currently only for en
        if (results.length < 15) {
          console.log("fallback");
          
          try {
            const lang = locale.value === 'fi' ? 'fi' : 'en'; // Determine language
            const semanticRes = await axios.get('/api/instruments/search/', {
              params: { q: searchTerm.value, lang: lang },
              withCredentials: true
            });
            results = results.concat(semanticRes.data);
          } catch (error) {
            console.error("Error during semantic search fallback:", error);
          }
        }
      }
    }

    searchedData.value = results
    currentPage.value = 1
    numberOfPages.value = Math.ceil(results.length / 15)

    updateVisibleData()
    isLoading.value = false // Set loading to false
  }

  // Function for data initialization based on active filters
  const initializePageFromCookies = () => {
    
    const cookies = Object.fromEntries(
    document.cookie.split('; ').map(cookie => {
      const [key, ...rest] = cookie.split('=')
      return [key.trim(), rest.join('=')]
    })
  )

  const FilterCookies = {}

  if (cookies.YksikkoFilter) {
    FilterCookies.yksikko = decodeURIComponent(cookies.YksikkoFilter)
  }
  if (cookies.HuoneFilter) {
    FilterCookies.huone = decodeURIComponent(cookies.HuoneFilter)
  }
  if (cookies.VastuuHFilter) {
    FilterCookies.vastuuhenkilo = decodeURIComponent(cookies.VastuuHFilter)
  }
  if (cookies.TilanneFilter) {
    FilterCookies.tilanne = decodeURIComponent(cookies.TilanneFilter)
  }

  if (Object.keys(FilterCookies).length > 0) {
    filterData(FilterCookies)
  }

  if (cookies.InstrumentSearchTerm) {
    searchData(decodeURIComponent(cookies.InstrumentSearchTerm))
  }

  if (cookies.CurrentPage) {
    const page = parseInt(cookies.CurrentPage, 10)
    if (!isNaN(page)) {
      currentPage.value = page
    }
  }

    updateVisibleData()
  }
  // TODO Add cookie flags for live build
  watch(currentPage, (newPage) => {
    document.cookie = `CurrentPage=${newPage}; Path=/` /*; Secure; SameSite=Strict*/
  })
  

  return { 
    data, 
    numberOfPages, 
    currentPage, 
    fetchData, 
    filterData, 
    updateVisibleData, 
    searchData, 
    deleteObject, 
    updateObject, 
    addObject, 
    filteredData, 
    searchedData, 
    isLoggedIn,
    sortColumn, 
    sortDirection,
    initializePageFromCookies,
    locale,
    isLoading // Expose isLoading
  }
})
