<script setup>
import { useDataStore } from '@/stores/data';
import { ref, onMounted, watch } from 'vue';
import Filter from './Filter.vue';

const store = useDataStore();
const searchTerm = ref('');
const showAdvancedSearch = ref(false);
const searchMode = ref('basic');

const searchModes = [
  {
    id: 'basic',
    label: 'Tarkka haku',
    description: 'Hakee kirjoittamasi sanat täsmälleen',
    icon: '🎯'
  },
  {
    id: 'fuzzy',
    label: 'Joustava haku',
    description: 'Löytää myös pienillä kirjoitusvirheillä',
    icon: '🔍'
  },
  {
    id: 'semantic',
    label: 'Älykäs haku',
    description: 'Ymmärtää merkityksen ja samankaltaisia käsitteitä',
    icon: '🧠'
  }
];

const performSearch = () => {
  store.searchData(searchTerm.value, searchMode.value);
};

const clearSearch = () => {
  searchTerm.value = '';
  performSearch();
};

const setAdvancedSearch = () => {
  showAdvancedSearch.value = !showAdvancedSearch.value;
};

const activateFilters = ref({
  yksikko: null,
  huone: null,
  vastuuhenkilo: null,
  tilanne: null
});

function onFilterChange({ filterName, value }) {
  activateFilters.value[filterName] = value;
  store.filterData({
    yksikko: activateFilters.value.yksikko,
    huone: activateFilters.value.huone,
    vastuuhenkilo: activateFilters.value.vastuuhenkilo,
    tilanne: activateFilters.value.tilanne,
  });
}

function onAllFiltersCleared(clearedFilters) {
  activateFilters.value = clearedFilters;
  store.filterData({
    yksikko: activateFilters.value.yksikko,
    huone: activateFilters.value.huone,
    vastuuhenkilo: activateFilters.value.vastuuhenkilo,
    tilanne: activateFilters.value.tilanne,
  });
}

onMounted(() => {
  const searchTermMatch = document.cookie.match(/InstrumentSearchTerm=([^;]+)/);
  if (searchTermMatch) {
    searchTerm.value = decodeURIComponent(searchTermMatch[1]);
  }

  const searchModeMatch = document.cookie.match(/InstrumentSearchMode=([^;]+)/);
  if (searchModeMatch) {
    searchMode.value = decodeURIComponent(searchModeMatch[1]);
  }
});

watch(searchMode, (newMode) => {
  document.cookie = `InstrumentSearchMode=${encodeURIComponent(newMode)}; path=/`; /*; Secure; SameSite=Strict*/
});
</script>

<template>
  <div class="container">
    <div class="search-container">
      <input 
        class="form-control" 
        v-model="searchTerm" 
        :placeholder="$t('message.placeholder')" 
        @keyup.enter="performSearch" 
      />
      <button class="btn btn-primary ms-2" @click="performSearch">
        {{ $t('message.haku_painike') }}
      </button>
      <button 
        v-if="searchTerm" 
        class="btn text-muted mx-1 clear-button" 
        @click="clearSearch" 
        data-bs-toggle="tooltip" 
        :title="$t('message.nollaa_haku')"
      >
        <i class="bi bi-x text-primary"></i>
      </button>
      <button class="btn no-wrap" @click="setAdvancedSearch">
        {{ showAdvancedSearch ? $t('message.perushaku') : $t('message.tarkennettu_haku') }}
      </button>
    </div>
    <transition name="slide-fade">
        <div v-show="showAdvancedSearch" class="advanced-search-container">
            <hr class="compact-hr" />
            
            <!-- Filters -->
            <div class="filters-section">
              <h4 class="filters-title">{{ $t('message.suodattimet') }}</h4>
              <Filter @filter-change="onFilterChange" @all-filters-cleared="onAllFiltersCleared" />
            </div>

            <!-- Search Mode Selection -->
            <div class="search-mode-section">
            <h4 class="search-mode-title">{{ $t('message.haun_tyyppi') }}</h4>
            <div class="search-modes">
                <label 
                v-for="mode in searchModes" 
                :key="mode.id"
                class="search-mode-option"
                :class="{ active: searchMode === mode.id }"
                :title="mode.description"
                >
                <input
                    type="radio"
                    :value="mode.id"
                    v-model="searchMode"
                    class="search-mode-radio"
                />
                <span class="search-mode-icon">{{ mode.icon }}</span>
                <span class="search-mode-label">{{ mode.label }}</span>
                </label>
            </div>
            </div>
        </div>
    </transition>
  </div>
</template>

<style scoped>
.container {
  background: var(--vt-c-white-soft);
  padding: 5px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
  border-radius: 0.5rem;
}

.search-container {
  display: flex;
  align-items: top;
  justify-content: flex-start;
  padding: 5px;
  gap: 5px;
}

.search-container .form-control {
  border-top-left-radius: 8px;
  border-bottom-left-radius: 8px;
  border-right: none;
  width: 80%;
}

.search-container .btn {
  margin-left: 0 !important;
}

.clear-button {
  width: 32px;
  height: 40px;
  display: flex;
  align-items: center;
  border: none;
  padding: 0.5rem;
  font-size: 2rem;
}

.clear-button:hover i {
  color: #dc3545 !important;
}

.no-wrap {
  white-space: nowrap;
  text-overflow: ellipsis;
  padding: 0;
  padding-left: 5px;
}

.compact-hr {
  margin: 0.25rem 0;
}

.advanced-search-container {
  padding-bottom: 5px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0;
}

.filters-section {
  width: 100%;
  margin: 0;
}

.filters-title {
  text-align: center;
  font-weight: 600;
  color: #333;
  margin-bottom: 0.5rem;
  font-size: 0.95rem;
}

.search-mode-section {
  width: 100%;
  margin-top: 0.5rem;
  padding: 0.5rem;
  background: #f8f9fa;
  border-radius: 0.5rem;
}

.search-mode-title {
  text-align: center;
  font-weight: 600;
  color: #333;
  margin-bottom: 0.5rem;
  font-size: 0.95rem;
}

.search-modes {
  display: flex;
  justify-content: center;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.search-mode-option {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.6rem 1rem;
  border: 2px solid var(--bs-border-color);
  border-radius: 0.5rem;
  cursor: pointer;
  transition: all 0.2s ease;
  background: var(--bs-body-bg);
  white-space: nowrap;
}

.search-mode-option:hover {
  border-color: var(--bs-primary);
  background-color: var(--bs-primary-bg-subtle);
}

.search-mode-option.active {
  border-color: var(--bs-primary);
  background-color: var(--bs-primary-bg-subtle);
}

.search-mode-radio {
  width: 18px;
  height: 18px;
  cursor: pointer;
  margin: 0;
  accent-color: var(--bs-primary);
}

.search-mode-icon {
  font-size: 1.1rem;
}

.search-mode-label {
  font-weight: 500;
  color: #333;
  font-size: 0.9rem;
}

input {
  width: 150px;
  height: 35px;
  padding: 5px;
  width: 100%;
  height: 40px;
  border-radius: 8px;
  overflow: hidden;
}

.slide-fade-enter-active,
.slide-fade-leave-active {
  transition: all 0.3s ease;
}
.slide-fade-enter-from,
.slide-fade-leave-to {
  max-height: 0;
  opacity: 0;
  padding-top: 0;
  padding-bottom: 0;
  margin-top: 0;
  margin-bottom: 0;
  overflow: hidden;
}
.slide-fade-enter-to,
.slide-fade-leave-from {
  max-height: 1000px; /* or a large enough value to fit content */
  opacity: 1;
  overflow: hidden;
}
</style>
