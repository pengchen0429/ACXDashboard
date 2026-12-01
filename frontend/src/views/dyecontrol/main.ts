import { createApp } from 'vue'
import Dyecontrol from './Dyecontrol.vue'

const mount = document.getElementById('dyecontrol-mount')

if (mount) createApp(Dyecontrol, {
	overviewUrl: mount.dataset.overviewUrl,
	inspectionUrl: mount.dataset.inspectionUrl,
	comparisonUrl: mount.dataset.comparisonUrl,
	processUrl: mount.dataset.processUrl,
	csrf: mount.dataset.csrf,
}).mount(mount)