# Sprite Sheet Tools for Blender

A Blender addon that provides tools for creating sprite sheets with individual light linking. Automatically creates isolated lighting setups where objects don't cast shadows on each other.

## Features

- **Individual Light Linking**: Creates separate lights with unique light linking for each object or child collection
- **Shadow Isolation**: Objects in the same scene won't cast shadows on each other
- **Child Collection Support**: Group objects in child collections to share one light
- **Easy-to-Use UI**: Simple panel in the 3D View sidebar

## Requirements

- Blender 5.0 or higher (uses light linking API)

## Installation

1. Download `SpriteSheet.py`
2. Open Blender
3. Go to **Edit → Preferences → Add-ons**
4. Click **Install** and select `SpriteSheet.py`
5. Enable the addon by checking the box next to "Sprite Sheet Tools"

## Usage

### Basic Setup

1. **Open the Addon Panel**
   - Press **N** to open the sidebar in the 3D View
   - Find the **Sprite Sheet Tools** tab
   - Open the **Light Linking** panel

2. **Prepare Your Scene**
   - Create a collection with your objects
   - Create and position a light (this will be used as a template)

3. **Create Light Linking**
   - **Select Target Collection**: Choose the collection containing your objects
   - **Select Light**: Choose the light to duplicate for each object
   - Click **OK**

### How It Works

#### For Direct Objects
Each object directly in the target collection gets:
- Its own duplicated light
- Individual light linking (only receives light from its dedicated light)
- Individual shadow linking (only casts shadows for its light)

#### For Child Collections
Each child collection within the target collection gets:
- ONE shared light for all objects in that child collection
- Objects within the same child collection won't cast shadows on each other
- Objects in different child collections remain isolated

### Example Workflow

```
Sprite Sheet Collection (Target Collection)
├── Object_1        → Gets Light_Object_1
├── Object_2        → Gets Light_Object_2
└── Object_3        → Gets Light_Object_3
    ├── Object_3a   → Shares Light_Object_3
    └── Object_3b   → Shares Light_Object_3
```

**Result**: 
- Object_1 and Object_2 don't shadow each other
- Object_3a and Object_3b share one light and do shadow each other, but not Object_1 nor Object_2
- All objects are properly isolated for sprite sheet rendering

### Tips

- **Original Light**: After running the tool, the original light is automatically hidden from viewport and disabled in renders
- **Light Position**: All duplicated lights maintain the same position, rotation, and scale as the original
- **Collection Names**: Lights are named after their target (e.g., `Light_ObjectName` or `Light_CollectionName`)
- **Light Linking Collections**: The addon creates data-only collections named `LL_*` for light linking purposes

## Troubleshooting

- **No light linking created**: Check the System Console (Window → Toggle System Console) for detailed error messages
- **Objects still shadowing**: Ensure you're using Blender 5.0+ and that light linking is supported
- **Addon not visible**: After installation, make sure to enable it in Preferences → Add-ons

## Version History

- **1.0.0** - First stable release with all core features
  - Individual light linking per object
  - Child collection support for grouped objects
  - Automatic shadow isolation
  - Clean, simple UI
  - Comprehensive documentation

<details>
<summary>Development versions (click to expand)</summary>

- **0.0.4** - Added documentation and GPL v3 license
- **0.0.3** - Hide original light after operation
- **0.0.2** - Added child collection support
- **0.0.1** - Initial release with basic light linking

</details>

## License

GNU General Public License v3.0 - See [LICENSE.md](LICENSE.md) for details

## Author

Magnus Pettersson

## Contributing

Feel free to submit issues, fork the repository, and create pull requests for any improvements.
