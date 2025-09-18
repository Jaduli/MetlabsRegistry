<script setup>
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import axios from 'axios'  // Tuo axios
import { useDataStore } from '@/stores/data'

const { t } = useI18n()

const showOverlay = ref(false)
const store = useDataStore()

const openOverlay = () => {
    showOverlay.value = true
}

const closeOverlay = () => {
    showOverlay.value = false
}

const logoutUser = async () => {
    const token = getCookie("Authorization");
    if (!token) {
        useDataStore.isLoggedIn = false;
    return;
    }

    try {
        // API-kutsu ulos kirjautumiseen
        const response = await axios.post('/api/logout/', {
            },
        {
            headers: {
                Authorization: `Token ${token}`
      }
            
        });
        console.log('Ulos kirjautuminen onnistui:', response.data);
        setCookie("Authorization", response.data.token, 180);
        store.isLoggedIn = false
        closeOverlay();
    } catch (error) {
        console.error('Virhe uloskirjautuessa:', error)
    }
}

// Haetaan keksi, jossa token
function getCookie(name) {
  const cookies = document.cookie.split(';');
  for (const cookie of cookies) {
    const [key, value] = cookie.trim().split('=');
    if (key === name) return value;
  }
  return null;
}

// Poistetaan vanha keksi
function setCookie(cname, cvalue, exdays) {
  const d = new Date();
  d.setDate(d.getDate() - exdays);
  let expires = "Expires="+ d.toUTCString();
  document.cookie = cname + "=" + cvalue + ";" + expires + "; path=/";
}

</script>

<template>
  <div class="logout-btn">
    <!-- Avausnappi -->
    <button v-if="store.isLoggedIn" class="logout-button" @click="openOverlay">{{ t('message.kirjaudu_ulos_painike') }}</button>

    <!-- Overlay näkyy vain, kun showOverlay on true -->
    <div v-if="showOverlay" class="overlay-backdrop">
      <div class="overlay-content">
        <h3>{{ t('message.kirjaudu_ulos') }}</h3>
        <p></p>
        
        <div class="button-row">
            <button @click="logoutUser" class="confirm-button">
                {{ t('message.kyllä_vastaus') }}
            </button>
            <button @click="closeOverlay" class="cancel-button">
                {{ t('message.ei_vastaus') }}
            </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* Puoliläpinäkyvä tausta overlaylle */
.overlay-backdrop {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-color: rgba(0, 0, 0, 0.5);
  z-index: 1031;
}

/* Keskitetty sisältö overlayn sisällä */
.overlay-content {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  background: #fff;
  padding: 2em;
  border-radius: 4px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.3);
}

.logout-button {
  padding: 5px 10px;
  margin-left: 5px;
  margin-right: 20px;
  background-color: #cf286f;
  color: white;
  border: none;
  cursor: pointer;
  border-radius: 5px;
  text-align: center;
  white-space: nowrap;
}

.logout-button:hover {
  background-color: #F5A5C8;
}

.confirm-button {
  padding: 5px 10px;
  margin-left: 10px;
  background-color: #4E008E;
  color: white;
  border: none;
  cursor: pointer;
  border-radius: 5px;
  text-align: center;
  white-space: nowrap;
}

.confirm-button:hover {
  background-color: #ab9bcb;
}

.cancel-button {
  padding: 5px 10px;
  margin-left: 10px;
  background-color: #4E008E;
  color: white;
  border: none;
  cursor: pointer;
  border-radius: 5px;
  text-align: center;
  white-space: nowrap;
}

.cancel-button:hover {
  background-color: #ab9bcb;
}

</style>