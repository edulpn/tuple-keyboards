"""Pictures of solids, drawn off screen with VTK, which comes with CadQuery."""
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import cadquery as cq
import vtk
from vtk.util.numpy_support import vtk_to_numpy

SIZE, MARGIN = (2000, 1300), 30                # pixels
FINE = (0.05, 0.2)                              # mm and radians a mesh may be off the real shape
SHARP = 30.0                                    # degrees between two faces that make an edge


@dataclass(frozen=True)
class Thing:
    body: cq.Shape
    colour: tuple[float, float, float]
    at: tuple[float, float, float] = (0.0, 0.0, 0.0)
    mirrored: bool = False                      # left and right change places, before it is moved


def draw(things: Iterable[Thing], file: Path, look_from: tuple[float, float, float], up=(0.0, 0.0, 1.0), zoom: float = 1.0) -> None:
    """Seen from a direction, and as large as fits."""
    scene, window = vtk.vtkRenderer(), vtk.vtkRenderWindow()
    scene.SetBackground(1, 1, 1)
    window.SetOffScreenRendering(1)
    window.SetMultiSamples(8)
    window.SetSize(*SIZE)
    window.AddRenderer(scene)
    lights = vtk.vtkLightKit()
    lights.SetKeyLightIntensity(0.9)
    lights.AddLightsToRenderer(scene)
    for thing in things:
        scene.AddActor(_actor(thing))
    camera = scene.GetActiveCamera()
    camera.SetFocalPoint(0, 0, 0)
    camera.SetPosition(*look_from)
    camera.SetViewUp(*up)
    camera.SetViewAngle(18)
    scene.ResetCamera()
    camera.Zoom(zoom)
    scene.ResetCameraClippingRange()
    window.Render()
    grab, writer = vtk.vtkWindowToImageFilter(), vtk.vtkPNGWriter()
    grab.SetInput(window)
    grab.ReadFrontBufferOff()
    file.parent.mkdir(parents=True, exist_ok=True)
    writer.SetFileName(str(file))
    writer.SetInputData(_cropped(grab))
    writer.Write()


def _cropped(grab: vtk.vtkWindowToImageFilter) -> vtk.vtkImageData:
    """Without the white around it, but for a margin."""
    grab.Update()
    image = grab.GetOutput()
    wide, high, _ = image.GetDimensions()
    drawn = (vtk_to_numpy(image.GetPointData().GetScalars()).reshape(high, wide, -1) < 250).any(axis=2)
    (y0, y1), (x0, x1) = ((line.nonzero()[0][0], line.nonzero()[0][-1]) for line in (drawn.any(axis=1), drawn.any(axis=0)))
    cut = vtk.vtkExtractVOI()
    cut.SetInputData(image)
    cut.SetVOI(max(x0 - MARGIN, 0), min(x1 + MARGIN, wide - 1), max(y0 - MARGIN, 0), min(y1 + MARGIN, high - 1), 0, 0)
    cut.Update()
    return cut.GetOutput()


def _actor(thing: Thing) -> vtk.vtkActor:
    corners, triangles = thing.body.tessellate(*FINE)
    points, faces, mesh = vtk.vtkPoints(), vtk.vtkCellArray(), vtk.vtkPolyData()
    for corner in corners:
        points.InsertNextPoint(-corner.x if thing.mirrored else corner.x, corner.y, corner.z)
    for triangle in triangles:
        faces.InsertNextCell(3)
        for i in reversed(triangle) if thing.mirrored else triangle:
            faces.InsertCellPoint(i)
    mesh.SetPoints(points)
    mesh.SetPolys(faces)
    normals, mapper, actor = vtk.vtkPolyDataNormals(), vtk.vtkPolyDataMapper(), vtk.vtkActor()
    normals.SetInputData(mesh)
    normals.SetFeatureAngle(SHARP)
    mapper.SetInputConnection(normals.GetOutputPort())
    actor.SetMapper(mapper)
    actor.SetPosition(*thing.at)
    actor.GetProperty().SetColor(*thing.colour)
    actor.GetProperty().SetSpecular(0.08)
    return actor
