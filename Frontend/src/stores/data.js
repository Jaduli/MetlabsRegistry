import { ref } from 'vue'
import { defineStore } from 'pinia'
import axios from 'axios'
import levenshtein from 'js-levenshtein'

export const useDataStore = defineStore('dataStore', () => {
  const originalData = ref([])
  const data = ref([])
  const filteredData = ref([])
  const searchedData = ref([])
  const currentPage = ref(1)
  const numberOfPages = ref(1)
  const isLoggedIn = ref(false)
  const sortColumn = ref('')
  const sortDirection = ref('none')
 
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

  const fetchData = async () => {
    try {
      const res = await axios.get('/api/instruments/')
      originalData.value = res.data
      data.value = res.data.slice(0, 15)
      numberOfPages.value = Math.ceil(res.data.length / 15)
      searchedData.value = res.data
      filteredData.value = res.data
    } catch (error) {
      console.log('Error fetching data: ', error);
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
    filteredData.value = originalData.value.filter(item => {
    let match = true
    if (yksikko) {
    match = match && item.yksikko === yksikko
     }
    if (huone) {
    match = match && item.huone === huone
     }
    if (vastuuhenkilo) {
    match = match && item.vastuuhenkilo === vastuuhenkilo
     }
    if (tilanne) {
    match = match && item.tilanne === tilanne
     }
    return match
     })
    searchedData.value = filteredData.value
    currentPage.value = 1
    numberOfPages.value = Math.ceil(searchedData.value.length / 15)
    updateVisibleData()
     }

  // Check if search term fuzzy matches the text
  const fuzzyMatch = (text, searchTerm) => {
    if (!text) return false

    const lowerText = text.toLowerCase()
    const lowerSearch = searchTerm.toLowerCase()

    // Exact substring match (highest priority)
    if (lowerText.includes(lowerSearch)) {
      return true
    }

    // For short search terms (< 4 chars), only do exact match
    if (lowerSearch.length < 4) {
      return false
    }

    // Split text into words and check each word
    const words = lowerText.split(/\s+/)
    const maxDistance = lowerSearch.length <= 6 ? 1 : 2 // Allow 1-2 typos

    for (const word of words) {
      // Check if word starts similarly
      if (word.startsWith(lowerSearch.substring(0, 3))) {
        const dist = levenshtein(word, lowerSearch)
        if (dist <= maxDistance) {
          return true
        }
      }

      // Check substrings of the word
      for (let i = 0; i <= word.length - lowerSearch.length + maxDistance; i++) {
        const substring = word.substring(i, i + lowerSearch.length + maxDistance)
        const dist = levenshtein(substring, lowerSearch)
        if (dist <= maxDistance) {
          return true
        }
      }
    }

    return false
  }

  // Calculate relevance score for search results
  const getSearchScore = (item, searchTerm) => {
    const lowerSearch = searchTerm.toLowerCase()
    let score = 0

    // Priority fields (higher scores = shown first)
    // Exact match in product name = highest priority
    if (item.tuotenimi?.toLowerCase() === lowerSearch) score += 1000
    else if (item.tuotenimi?.toLowerCase().includes(lowerSearch)) score += 500
    else if (fuzzyMatch(item.tuotenimi, searchTerm)) score += 100

    // Brand/model is second priority
    if (item.merkki_ja_malli?.toLowerCase() === lowerSearch) score += 800
    else if (item.merkki_ja_malli?.toLowerCase().includes(lowerSearch)) score += 400
    else if (fuzzyMatch(item.merkki_ja_malli, searchTerm)) score += 80

    // Other important fields
    if (fuzzyMatch(item.tay_numero, searchTerm)) score += 50
    if (fuzzyMatch(item.sarjanumero, searchTerm)) score += 40
    if (fuzzyMatch(item.yksikko, searchTerm)) score += 30
    if (fuzzyMatch(item.vastuuhenkilo, searchTerm)) score += 25
    if (fuzzyMatch(item.kampus, searchTerm)) score += 20
    if (fuzzyMatch(item.rakennus, searchTerm)) score += 20
    if (fuzzyMatch(item.huone, searchTerm)) score += 20
    if (fuzzyMatch(item.tilanne, searchTerm)) score += 15
    if (fuzzyMatch(item.toimittaja, searchTerm)) score += 10
    if (fuzzyMatch(item.lisatieto, searchTerm)) score += 5
    if (fuzzyMatch(item.vanha_sijainti, searchTerm)) score += 5
    if (fuzzyMatch(item.toimituspvm?.toString(), searchTerm)) score += 5
    if (fuzzyMatch(item.id?.toString(), searchTerm)) score += 5

    return score
  }

  const searchData = (searchTerm) => {
    if (!searchTerm) {
      searchedData.value = [...filteredData.value]
      currentPage.value = 1
      numberOfPages.value = Math.ceil(searchedData.value.length / 15)
      updateVisibleData()
      return
    }

    // Get all items with scores
    const scoredResults = filteredData.value
      .map(item => ({
        item,
        score: getSearchScore(item, searchTerm)
      }))
      .filter(result => result.score > 0) // Only keep items with matches
      .sort((a, b) => b.score - a.score) // Sort by score (highest first)
      .map(result => result.item) // Extract just the items

    searchedData.value = scoredResults

    currentPage.value = 1
    numberOfPages.value = Math.ceil(searchedData.value.length / 15)
    updateVisibleData()

  }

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
    sortDirection
  }
})
