const { resolveImage } = require('../../utils/api');

Component({
  options: { styleIsolation: 'apply-shared' },
  properties: {
    dish: { type: Object, value: {}, observer: '_onDishChange' },
    showCounts: { type: Boolean, value: false },
    showRemove: { type: Boolean, value: false }
  },
  data: {
    resolvedImage: ''
  },
  methods: {
    _onDishChange(dish) {
      if (dish) {
        const img = dish.cover_image || (dish.dish && dish.dish.cover_image) || '';
        this.setData({ resolvedImage: resolveImage(img) });
      }
    },
    onTap() {
      const d = this.data.dish;
      this.triggerEvent('tap', { id: d.dish_id || (d.dish && d.dish.id) || d.id });
    },
    onRemove() {
      const d = this.data.dish;
      this.triggerEvent('remove', { id: d.dish_id || (d.dish && d.dish.id) || d.id });
    },
    onImageError() {
      // Image failed to load - the gray background is sufficient
    }
  }
});
