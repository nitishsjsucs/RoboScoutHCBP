from django.shortcuts import render

def viewer(request):
    return render(request, 'viewer.html')

def debug_viewer(request):
    return render(request, 'debug_viewer.html')
