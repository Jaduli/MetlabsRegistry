<script setup>
import { ref, onMounted } from 'vue';
import Data from '@/components/Data.vue';
import AddOverlay from '@/components/AddOverlay.vue';
import Pagination from '@/components/Pagination.vue';
import InstrumentSearch from '@/components/InstrumentSearch.vue';
const dataComponent = ref(null)

function handleNewInstrument(item) {
  if (dataComponent.value) {
    dataComponent.value.openOverlay(item);
  }
}
</script>

<template>
  <div class="home-root">
    <div class="actions-wrapper p-2 mb-2">
      <div class="search-center">
        <InstrumentSearch />
      </div>
      <div >
        <AddOverlay @new-instrument-added="handleNewInstrument" />
      </div>
    </div>

    <div class="data">
      <Data ref="dataComponent" />
      <Pagination />
    </div>
  </div>
</template>

<style scoped>
.home-root {
  display: flex;
  flex-direction: column;
  box-sizing: border-box;
  height: 100%;
}

.actions-wrapper {
  position: relative;
  width: 100%;
  background: var(--bs-secondary-bg-subtle);
  border-radius: 8px;
  padding: 0.5rem;
  z-index: 11;
  display: flex;
  justify-content: center;
  align-items: center;
}

.search-center {
  width: 60%;
  max-width: 800px;
  min-width: 300px;
}

.actions-wrapper > div:last-child {
  position: absolute;
  right: 0.5rem;
  display: flex;
  align-items: center;
  flex-shrink: 0;
}

.nav-item {
  margin-right: 20px;
}
</style>
